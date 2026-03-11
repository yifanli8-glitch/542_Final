#!/usr/bin/env python3
"""
Test script for Realtime Voice Assistant with OpenWakeWord + RAG
"""

import sys
import os
import signal

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer
from realtime_voice_assistant_rag import RealtimeVoiceAssistantRAG


def main():
    """Test the integrated voice assistant"""
    print("=" * 60)
    print("Realtime Voice Assistant Test")
    print("OpenWakeWord + RAG + Realtime API")
    print("=" * 60)
    
    # Create Qt application
    app = QApplication(sys.argv)
    
    # Create voice assistant
    print("\nInitializing voice assistant...")
    voice = RealtimeVoiceAssistantRAG()
    
    # Setup signal handler for Ctrl+C
    def signal_handler(sig, frame):
        print("\n\nReceived Ctrl+C, stopping...")
        voice.stop_listening()
        app.quit()
    
    signal.signal(signal.SIGINT, signal_handler)
    
    # Connect signals
    def on_wake_word(text):
        print(f"\n>>> Wake word detected: '{text}'")
        print(">>> Starting conversation...")
    
    def on_speech(text):
        print(f"\n[User] {text}")
    
    def on_response(text):
        print(f"[AI] {text}")
    
    def on_speaking_done():
        print("[Audio playback complete]")
    
    def on_error(error):
        print(f"\n!!! Error: {error}")
    
    voice.wake_word_detected.connect(on_wake_word)
    voice.speech_recognized.connect(on_speech)
    voice.response_ready.connect(on_response)
    voice.speaking_finished.connect(on_speaking_done)
    voice.error_occurred.connect(on_error)
    
    # Start listening
    print("\nStarting wake word detection...")
    print("Say 'iroi' to activate")
    print("(Press Ctrl+C to exit)")
    print()
    
    voice.start_listening(audio_mode=True)
    
    # Setup a timer to allow KeyboardInterrupt to be caught
    timer = QTimer()
    timer.timeout.connect(lambda: None)
    timer.start(100)
    
    # Run application
    exit_code = app.exec()
    
    # Cleanup on exit
    print("\nCleaning up...")
    voice.stop_listening()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
