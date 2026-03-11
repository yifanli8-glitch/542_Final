#!/usr/bin/env python3
"""
Test wake word detection on audio files using openWakeWord
Supports WAV, M4A, MP3 and other audio formats
"""

import os
import sys
import wave
import numpy as np
import tempfile
import subprocess

# Try to import openWakeWord
try:
    from openwakeword import Model
    OWW_AVAILABLE = True
except ImportError:
    OWW_AVAILABLE = False
    print("Error: openwakeword not installed. Run: pip install openwakeword")
    sys.exit(1)

# Try to import pydub for audio conversion
try:
    from pydub import AudioSegment
    PYDUB_AVAILABLE = True
except ImportError:
    PYDUB_AVAILABLE = False
    print("Warning: pydub not installed. M4A/MP3 conversion may fail.")
    print("  Install: pip install pydub")
    print("  For M4A support, also install: pip install pydub[mp4]")


def convert_audio_to_wav(input_path: str, output_path: str = None, sample_rate: int = 16000) -> str:
    """
    Convert audio file to WAV format (16kHz, mono, S16_LE)
    
    Args:
        input_path: Input audio file path
        output_path: Output WAV file path (if None, creates temp file)
        sample_rate: Target sample rate (default 16000)
    
    Returns:
        Path to converted WAV file
    """
    if output_path is None:
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
            output_path = f.name
    
    # Try pydub first (works without system ffmpeg if ffmpeg-python is installed)
    if PYDUB_AVAILABLE:
        try:
            # Load audio file
            audio = AudioSegment.from_file(input_path)
            
            # Convert to mono, 16kHz, 16-bit
            audio = audio.set_channels(1)  # Mono
            audio = audio.set_frame_rate(sample_rate)  # 16kHz
            audio = audio.set_sample_width(2)  # 16-bit (2 bytes)
            
            # Export as WAV
            audio.export(output_path, format="wav")
            return output_path
        except Exception as e:
            print(f"Warning: pydub conversion failed: {e}")
            print("  Trying ffmpeg fallback...")
    
    # Fallback to ffmpeg command line
    cmd = [
        'ffmpeg',
        '-i', input_path,
        '-ar', str(sample_rate),  # Sample rate
        '-ac', '1',                # Mono
        '-sample_fmt', 's16',      # 16-bit signed integer
        '-y',                      # Overwrite output
        output_path
    ]
    
    try:
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        if result.returncode != 0:
            print(f"Error: ffmpeg conversion failed: {result.stderr}")
            return None
        
        return output_path
    except FileNotFoundError:
        print("Error: Neither pydub nor ffmpeg available for audio conversion.")
        print("  Install one of:")
        print("    pip install pydub")
        print("    sudo apt install ffmpeg (or use alternative package manager)")
        return None
    except Exception as e:
        print(f"Error: Conversion failed: {e}")
        return None


def wav_to_numpy(wav_path: str) -> np.ndarray:
    """
    Convert WAV file to numpy array (int16)
    
    Args:
        wav_path: Path to WAV file
    
    Returns:
        numpy array of audio samples (int16)
    """
    try:
        with wave.open(wav_path, 'rb') as wav_file:
            frames = wav_file.readframes(wav_file.getnframes())
            # Convert to int16 numpy array
            audio_data = np.frombuffer(frames, dtype=np.int16)
            return audio_data
    except Exception as e:
        print(f"Error: Failed to read WAV file: {e}")
        return np.array([], dtype=np.int16)


def test_audio_file(audio_path: str, model: Model, threshold: float = 0.5, chunk_size: int = 1280):
    """
    Test wake word detection on an audio file
    
    Args:
        audio_path: Path to audio file
        model: openWakeWord Model instance
        threshold: Confidence threshold (default 0.5)
        chunk_size: Audio chunk size for processing (default 1280 samples = 80ms at 16kHz)
    
    Returns:
        tuple: (filename, detected, max_confidence, detection_count)
    """
    filename = os.path.basename(audio_path)
    
    # Convert to WAV if needed
    if not audio_path.lower().endswith('.wav'):
        wav_path = convert_audio_to_wav(audio_path)
        if wav_path is None:
            print(f"❌ {filename:40s} - Conversion failed")
            return (filename, False, 0.0, 0)
        temp_wav = True
    else:
        wav_path = audio_path
        temp_wav = False
    
    try:
        # Load audio as numpy array
        audio_data = wav_to_numpy(wav_path)
        
        if len(audio_data) == 0:
            print(f"❌ {filename:40s} - Failed to load audio")
            return (filename, False, 0.0, 0)
        
        # Process audio in chunks
        max_confidence = 0.0
        detections = []
        
        # Process in chunks (openWakeWord typically processes ~80ms chunks)
        for i in range(0, len(audio_data), chunk_size):
            chunk = audio_data[i:i+chunk_size]
            
            if len(chunk) < chunk_size:
                # Pad last chunk if needed
                chunk = np.pad(chunk, (0, chunk_size - len(chunk)), mode='constant')
            
            try:
                prediction = model.predict(chunk)
                confidence = prediction.get("eyeroeee", 0.0)
                
                if confidence > max_confidence:
                    max_confidence = confidence
                
                # Record detections above threshold
                if confidence > threshold:
                    time_sec = i / 16000.0
                    detections.append((time_sec, confidence))
            except Exception:
                continue
        
        # Print result
        detected = max_confidence > threshold
        status = "✅ DETECTED" if detected else "❌ Not detected"
        print(f"{status} {filename:40s} - Max: {max_confidence:.3f} ({len(detections)} detections)")
        
        return (filename, detected, max_confidence, len(detections))
        
    finally:
        # Clean up temp file
        if temp_wav and os.path.exists(wav_path):
            os.unlink(wav_path)


def main():
    """Main function"""
    print("openWakeWord Audio File Tester")
    print("="*60)
    
    # Check for model file
    script_dir = os.path.dirname(os.path.abspath(__file__))
    model_dir = os.path.join(script_dir, "model")
    model_path = os.path.join(model_dir, "eyeroeee.onnx")
    
    if not os.path.exists(model_path):
        print(f"Error: Model file not found: {model_path}")
        sys.exit(1)
    
    # Download base models if needed
    try:
        import openwakeword.utils
        openwakeword.utils.download_models()
    except Exception:
        pass
    
    # Load model
    try:
        model = Model(
            wakeword_models=[model_path],
            inference_framework="onnx"
        )
    except Exception as e:
        print(f"Error: Failed to load model: {e}")
        sys.exit(1)
    
    # Get audio files directory
    audio_dir = os.path.join(script_dir, "voice_file")
    
    if not os.path.exists(audio_dir):
        print(f"Error: Audio directory not found: {audio_dir}")
        sys.exit(1)
    
    # Get all audio files
    audio_files = []
    for ext in ['.wav', '.m4a', '.mp3', '.flac', '.ogg', '.aac']:
        audio_files.extend([
            os.path.join(audio_dir, f)
            for f in os.listdir(audio_dir)
            if f.lower().endswith(ext)
        ])
    
    if not audio_files:
        print(f"No audio files found in: {audio_dir}")
        sys.exit(1)
    
    audio_files.sort()
    print(f"Found {len(audio_files)} audio file(s), threshold: 0.5\n")
    
    # Test each file and collect results
    results = []
    for audio_file in audio_files:
        result = test_audio_file(audio_file, model, threshold=0.5)
        if result:
            results.append(result)
    
    # Print statistics
    print("\n" + "="*60)
    print("Statistics")
    print("="*60)
    
    if results:
        total = len(results)
        detected = sum(1 for r in results if r[1])
        not_detected = total - detected
        
        print(f"Total files tested: {total}")
        print(f"✅ Detected:        {detected} ({detected/total*100:.1f}%)")
        print(f"❌ Not detected:    {not_detected} ({not_detected/total*100:.1f}%)")
        
        if detected > 0:
            detected_results = [r for r in results if r[1]]
            avg_confidence = sum(r[2] for r in detected_results) / len(detected_results)
            max_conf = max(r[2] for r in detected_results)
            min_conf = min(r[2] for r in detected_results)
            print(f"\nConfidence (detected files):")
            print(f"  Average: {avg_confidence:.3f}")
            print(f"  Max:     {max_conf:.3f}")
            print(f"  Min:     {min_conf:.3f}")
        
        if not_detected > 0:
            not_detected_results = [r for r in results if not r[1]]
            avg_confidence = sum(r[2] for r in not_detected_results) / len(not_detected_results)
            max_conf = max(r[2] for r in not_detected_results)
            print(f"\nConfidence (not detected files):")
            print(f"  Average: {avg_confidence:.3f}")
            print(f"  Max:     {max_conf:.3f}")
    
    print("="*60)


if __name__ == "__main__":
    main()
