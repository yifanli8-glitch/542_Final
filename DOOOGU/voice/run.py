import asyncio
import logging
import sys
import os
import json
from typing import Optional

# Prefer arecord version (no pyaudio required)
try:
    from mic_stream_arecord import MicrophoneStreamArecord as MicrophoneStream
    USE_ARECORD = True
    print("Using arecord for microphone input")
except ImportError:
    from mic_stream import MicrophoneStream
    USE_ARECORD = False
    print("Using pyaudio for microphone input")

from local_peer import LocalPeer
import config

# Only import utils when using pyaudio
if not USE_ARECORD:
    from utils import get_audio_device_by_name, get_audio_device_by_index

# Show key startup info, but keep noisy modules quiet
logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger("run")
logger.setLevel(logging.INFO)


def require_device(name: Optional[str], kind: str):
    """
    Resolve an audio device index by explicit index first, then name, or allow
    None to fall back to PyAudio default device.
    (Only used when USE_ARECORD is False)
    """
    if USE_ARECORD:
        return None  # arecord doesn't need device index
    
    # Prefer explicit index if provided
    if kind == "input":
        idx = get_audio_device_by_index(getattr(config, "INPUT_DEVICE_INDEX", None))
    else:
        idx = get_audio_device_by_index(getattr(config, "OUTPUT_DEVICE_INDEX", None))

    # If no explicit index and name is blank/None, let PyAudio choose default
    if idx is None and (not name):
        return None

    # Fallback to name search
    if idx is None:
        idx = get_audio_device_by_name(name)
    if idx is None:
        logger.error("Could not find %s device containing name '%s'", kind, name)
        sys.exit(1)
    return idx


async def main():
    if config.OPENAI_API_KEY == "YOUR_OPENAI_API_KEY" or not config.OPENAI_API_KEY:
        logger.error("Please set OPENAI_API_KEY in config.py")
        return

    # Use device name directly when using arecord
    device_name = getattr(config, 'MIC_DEVICE_NAME', 'hw:2,0')
    
    input_settings = {
        "rate": config.AUDIO["rate"],
        "channels": config.AUDIO["channels"],
        "chunk_size": config.AUDIO["chunk_size"],
        "input_gain": config.AUDIO.get("input_gain", 1.0),
        "minimum_volume": 0.0,
    }

    # Create microphone stream (automatically selects arecord or pyaudio)
    try:
        mic_track = MicrophoneStream(
            mic_settings=input_settings,
            device_name=device_name,  # arecord version uses this
            audio_stream=None,
        )
    except TypeError:
        # Fallback to pyaudio version (no device_name parameter)
        out_idx = require_device(config.OUTPUT_DEVICE_NAME, "output")
        in_idx = require_device(config.INPUT_DEVICE_NAME, "input")
        mic_track = MicrophoneStream(
            mic_settings=input_settings,
            audio_device_index=in_idx,
            audio_stream=None,
        )

    local_peer = LocalPeer(
        api_key=config.OPENAI_API_KEY,
        prompt_payload=config.PROMPT_PAYLOAD,
    )

    # Start peer connection
    logger.info("Connecting to OpenAI Realtime API...")
    await local_peer.start(add_audio=True, input_track=mic_track)
    
    # Send offer to establish WebRTC connection
    await local_peer.send_offer()
    
    # Wait for DataChannel to open
    start_time = asyncio.get_event_loop().time()
    while asyncio.get_event_loop().time() - start_time < 15.0:
        if local_peer.data_channel and local_peer.data_channel.readyState == "open":
            break
        await asyncio.sleep(0.5)
    else:
        raise RuntimeError("DataChannel failed to open within 15 seconds")
    
    # Send session configuration
    config_event = {
        "type": "session.update",
        "session": {
            "modalities": ["text", "audio"],
            "voice": "alloy",
            "instructions": "You are a helpful assistant. Please respond naturally.",
            "input_audio_format": "pcm16",
            "output_audio_format": "pcm16",
            "input_audio_transcription": {
                "model": "whisper-1"
            },
            "turn_detection": {
                "type": "server_vad",
                "threshold": 0.5,
                "prefix_padding_ms": 300,
                "silence_duration_ms": 500
            }
        }
    }
    local_peer.data_channel.send(json.dumps(config_event))
    logger.info("Connected. Listening... (Press Ctrl+C to exit)")
    
    text_buf: list[str] = []
    audio_transcript_buf: list[str] = []
    user_input_buf: list[str] = []
    
    try:
        while True:
            ev = await local_peer.recv_event(timeout=3000.0)
            if isinstance(ev, dict):
                etype = ev.get("type")
                
                # Handle user input transcription (silently, don't print due to timing issues)
                if etype == "conversation.item.input_audio_transcription.delta":
                    text = ev.get("delta") or ""
                    if text:
                        user_input_buf.append(text)
                    continue
                    
                if etype == "conversation.item.input_audio_transcription.completed":
                    # Clear buffer but don't print (transcription arrives after AI response)
                    user_input_buf.clear()
                    continue
                
                # Handle AI audio transcription
                if etype == "response.audio_transcript.delta":
                    text = ev.get("delta") or ""
                    if text:
                        audio_transcript_buf.append(text)
                        print(text, end="", flush=True)
                    continue
                    
                if etype == "response.audio_transcript.done":
                    transcript = ev.get("transcript") or ""
                    if audio_transcript_buf:
                        print()  # Just newline after streaming text
                        audio_transcript_buf.clear()
                    elif transcript:
                        print(f"\n{transcript}")
                    else:
                        print()
                    continue
                
                # Handle text output (for non-audio responses)
                if etype in ("response.output_text.delta", "response.text.delta"):
                    text = ev.get("delta") or ev.get("output_text") or ""
                    if text:
                        text_buf.append(text)
                    continue
                    
                if etype in ("response.output_text.done", "response.text.done"):
                    if text_buf:
                        print(f"\n{''.join(text_buf).strip()}")
                        text_buf.clear()
                    continue
                
                # Response completed
                if etype in ("response.completed", "response.done"):
                    if text_buf:
                        print(f"\n{''.join(text_buf).strip()}")
                        text_buf.clear()
                    if audio_transcript_buf:
                        print()
                        audio_transcript_buf.clear()
                    continue
            
            logger.debug("event: %s", ev)
    except KeyboardInterrupt:
        logger.info("Stopping...")
    finally:
        await local_peer.stop()
        mic_track.stop()


if __name__ == "__main__":
    asyncio.run(main())
