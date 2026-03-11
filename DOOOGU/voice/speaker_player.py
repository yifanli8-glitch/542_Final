import threading
import time
from typing import Dict, Optional

import numpy as np
import pyaudio
import queue
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("speaker_player")


class AudioMixerOutput:
    """
    Multi-stream audio mixer that always mixes all inputs into a single PyAudio
    output stream, running in its own background thread.

    - Call `new_stream()` to create an AudioStream.
    - Producers call `push`/`push_nowait`.
    - All streams are mixed sample-wise into one output.
    """

    def __init__(
        self,
        audio_output_settings,
        audio_device_index,
        record_mixed: bool = False,
    ):
        self.channels = audio_output_settings["channels"]
        self.rate = audio_output_settings["rate"]
        self.chunk_size = audio_output_settings["chunk_size"]
        self.frame_bytes = self.chunk_size * self.channels * 2  # int16 = 2 bytes

        self._p = pyaudio.PyAudio()
        try:
            self.stream = self._p.open(
                format=pyaudio.paInt16,
                channels=self.channels,
                rate=self.rate,
                output=True,
                frames_per_buffer=self.chunk_size,
                output_device_index=audio_device_index,
            )
        except Exception as e:
            logger.info("Opening output device %s failed: %s; retrying default", audio_device_index, e)
            # fallback to system default output
            self.stream = self._p.open(
                format=pyaudio.paInt16,
                channels=self.channels,
                rate=self.rate,
                output=True,
                frames_per_buffer=self.chunk_size,
            )

        # AudioStream -> queue of PCM bytes
        self._sources: Dict["AudioStream", queue.Queue[bytes]] = {}

        # AudioStream -> pending buffer (for arbitrary sized chunks)
        self._buffers: Dict["AudioStream", bytearray] = {}

        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._closed = False
        self._lock = threading.Lock()

        self._record_mixed = record_mixed
        self._mixed_recording: bytearray = bytearray()

    def new_stream(self) -> "AudioStream":
        stream = AudioStream(self)
        q: queue.Queue[bytes] = queue.Queue()
        with self._lock:
            self._sources[stream] = q
            self._buffers[stream] = bytearray()
        return stream

    def start(self) -> None:
        if self._thread is None or not self._thread.is_alive():
            self._stop_event.clear()
            self._thread = threading.Thread(
                target=self._mix_loop,
                name="AudioMixerOutputThread",
                daemon=True,
            )
            self._thread.start()

    def stop(self) -> None:
        if self._closed:
            return
        self._stop_event.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join()
        try:
            self.stream.stop_stream()
        except Exception:
            pass
        try:
            self.stream.close()
        except Exception:
            pass
        self._p.terminate()
        self._closed = True

    def get_mixed_recording(self, clear: bool = False) -> bytes:
        data = bytes(self._mixed_recording)
        if clear:
            self._mixed_recording.clear()
        return data

    # Internal helpers
    def _push(self, stream: "AudioStream", pcm_bytes: bytes) -> None:
        with self._lock:
            q = self._sources.get(stream)
        if q is None:
            return
        q.put(pcm_bytes)

    def _push_nowait(self, stream: "AudioStream", pcm_bytes: bytes) -> None:
        with self._lock:
            q = self._sources.get(stream)
        if q is None:
            return
        try:
            q.put_nowait(pcm_bytes)
        except queue.Full:
            pass

    def _fill_buffer_from_queue(self, stream: "AudioStream") -> None:
        buf = self._buffers[stream]
        q = self._sources[stream]
        while len(buf) < self.frame_bytes:
            try:
                chunk = q.get_nowait()
            except queue.Empty:
                break
            else:
                buf.extend(chunk)

    def _mix_loop(self) -> None:
        try:
            while not self._stop_event.is_set():
                with self._lock:
                    sources = list(self._sources.keys())
                if not sources:
                    time.sleep(0.01)
                    continue
                with self._lock:
                    for stream in sources:
                        if stream in self._buffers:
                            self._fill_buffer_from_queue(stream)
                    per_stream_arrays = []
                    for stream in sources:
                        buf = self._buffers.get(stream)
                        if buf is None:
                            continue
                        if len(buf) >= self.frame_bytes:
                            frame_bytes = bytes(buf[: self.frame_bytes])
                            del buf[: self.frame_bytes]
                        else:
                            needed = self.frame_bytes - len(buf)
                            frame_bytes = bytes(buf) + b"\x00" * needed
                            buf.clear()
                        arr = np.frombuffer(frame_bytes, dtype=np.int16).astype(
                            np.int32
                        )
                        per_stream_arrays.append(arr)

                if per_stream_arrays:
                    mixed = np.zeros_like(per_stream_arrays[0], dtype=np.int32)
                    for arr in per_stream_arrays:
                        mixed += arr
                    mixed_int16 = self._normalize_mixed(mixed)
                    mixed_bytes = mixed_int16.tobytes()
                    if self._record_mixed:
                        self._mixed_recording.extend(mixed_bytes)
                    try:
                        self.stream.write(mixed_bytes)
                    except Exception as e:
                        logger.info("audio write error: %s", e)
                        break
                else:
                    time.sleep(0.005)
        finally:
            try:
                self.stream.stop_stream()
                self.stream.close()
            except Exception:
                pass
            self._p.terminate()
            self._closed = True

    def _normalize_mixed(self, mixed_int32: np.ndarray) -> np.ndarray:
        if mixed_int32.size == 0:
            return mixed_int32.astype(np.int16)
        max_abs = np.max(np.abs(mixed_int32))
        if max_abs == 0:
            return np.zeros_like(mixed_int32, dtype=np.int16)
        target_peak = 32000.0
        if max_abs <= target_peak:
            return mixed_int32.astype(np.int16)
        gain = target_peak / float(max_abs)
        mixed_float = mixed_int32.astype(np.float32) * gain
        return mixed_float.astype(np.int16)


class AudioStream:
    def __init__(self, mixer: AudioMixerOutput):
        self._mixer = mixer

    async def push(self, pcm_bytes: bytes) -> None:
        self._mixer._push(self, pcm_bytes)

    def push_nowait(self, pcm_bytes: bytes) -> None:
        self._mixer._push_nowait(self, pcm_bytes)
