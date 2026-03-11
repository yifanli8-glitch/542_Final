#!/usr/bin/env python3
"""
P0 快速测试 - 验证新的录音+转录+门控流程
不需要运行 robot_ui.py，直接测试核心功能
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_basic_flow():
    """测试基本流程：录音 → 转录 → 门控 → LLM"""
    print("\n" + "="*80)
    print("P0 快速测试 - 录音 + 转录 + 门控流程")
    print("="*80)
    print()
    
    # 检查 API key
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        try:
            from config import OPENAI_API_KEY as config_key
            if config_key and "在这里填入你的API Key" not in config_key:
                api_key = config_key
                os.environ["OPENAI_API_KEY"] = api_key
        except:
            pass
    
    if not api_key:
        print("❌ Error: OPENAI_API_KEY not set")
        return False
    
    print("✅ API Key found")
    print()
    
    # 初始化语音助手
    print("Initializing voice assistant with RAG...")
    from voice.realtime_voice_assistant_rag import RealtimeVoiceAssistantRAG
    
    voice = RealtimeVoiceAssistantRAG()
    print()
    
    # 测试1：文本门控（不需要录音）
    print("="*80)
    print("TEST 1: Text-based gating (no recording)")
    print("="*80)
    print()
    
    test_queries = [
        ("How do I measure DC voltage?", "should PASS"),
        ("How do I use MATLAB?", "should FAIL"),
    ]
    
    for query, expected in test_queries:
        print(f"\nQuery: {query}")
        print(f"Expected: {expected}")
        print("-" * 80)
        
        response = voice.chat_with_rag(query)
        
        print("-" * 80)
        print(f"Response: {response[:100]}...")
        print()
        
        if "can't find" in response.lower():
            result = "BLOCKED"
        else:
            result = "PASSED"
        
        print(f"Result: {result}")
        print()
    
    print("="*80)
    print("✅ Text-based gating test complete")
    print("="*80)
    print()
    
    # 测试2：录音和转录（可选）
    print("="*80)
    print("TEST 2: Recording and Transcription (optional)")
    print("="*80)
    print()
    
    choice = input("Do you want to test recording? (y/n): ")
    if choice.lower() == 'y':
        print("\n🎤 Recording will start in 3 seconds...")
        print("Please speak a question (e.g., 'How do I measure DC voltage?')")
        import time
        time.sleep(3)
        
        # 录音
        wav_path = voice.record_audio(duration=5)
        if wav_path and os.path.exists(wav_path):
            print(f"✅ Recording saved: {wav_path}")
            
            # 转录
            transcript = voice.transcribe_audio(wav_path)
            if transcript:
                print(f"✅ Transcription: {transcript}")
                
                # 测试门控
                response = voice.chat_with_rag(transcript)
                print(f"✅ Response: {response[:100]}...")
                
                # TTS（可选）
                choice2 = input("\nDo you want to test TTS? (y/n): ")
                if choice2.lower() == 'y':
                    audio_path = voice.text_to_speech(response)
                    if audio_path:
                        print(f"✅ TTS saved: {audio_path}")
                        voice.play_audio(audio_path)
                        os.unlink(audio_path)
            
            os.unlink(wav_path)
        else:
            print("❌ Recording failed")
    
    print()
    print("="*80)
    print("🎉 P0 Quick Test Complete!")
    print("="*80)
    print()
    print("Next steps:")
    print("1. If text-based gating works → Gate logic is correct ✅")
    print("2. If recording works → Audio pipeline is ready ✅")
    print("3. Run full test: python3 robot_ui.py (press 9 for QA)")
    print()
    
    return True


if __name__ == "__main__":
    try:
        test_basic_flow()
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
