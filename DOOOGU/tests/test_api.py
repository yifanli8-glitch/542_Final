#!/usr/bin/env python3
"""
测试 OpenAI API 是否能用
"""

import os
import base64

# 读取配置
try:
    from config import OPENAI_API_KEY
except ImportError:
    OPENAI_API_KEY = None

print("=" * 50)
print("OpenAI API 测试")
print("=" * 50)

# 检查 API Key
if not OPENAI_API_KEY or OPENAI_API_KEY == "在这里填入你的API Key":
    print("\n❌ 请先在 config.py 中设置 OPENAI_API_KEY")
    print("   打开 config.py，把第12行改成你的 API Key")
    exit(1)

print(f"\n✅ API Key 已设置: {OPENAI_API_KEY[:8]}...{OPENAI_API_KEY[-4:]}")

# 检查 openai 库
try:
    from openai import OpenAI
    print("✅ openai 库已安装")
except ImportError:
    print("\n❌ openai 库未安装，请运行:")
    print("   pip install openai")
    exit(1)

# 创建客户端
client = OpenAI(api_key=OPENAI_API_KEY)

# 测试1: 简单文字对话
print("\n" + "-" * 50)
print("测试1: GPT 文字对话")
print("-" * 50)

try:
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": "Say 'Hello DOGU!' in one sentence."}],
        max_tokens=50
    )
    print(f"✅ GPT回复: {response.choices[0].message.content}")
except Exception as e:
    print(f"❌ GPT错误: {e}")

# 测试2: TTS 文字转语音
print("\n" + "-" * 50)
print("测试2: TTS 文字转语音")
print("-" * 50)

try:
    response = client.audio.speech.create(
        model="tts-1",
        voice="alloy",
        input="Hello! I am DOGU, your robot assistant."
    )
    
    # 保存音频
    audio_path = "/home/shaolzr/Documents/DOGU/test_audio.mp3"
    response.stream_to_file(audio_path)
    print(f"✅ TTS成功! 音频已保存到: {audio_path}")
    print("   你可以用播放器打开听一下")
except Exception as e:
    print(f"❌ TTS错误: {e}")

# 测试3: GPT-Audio 音频对话
print("\n" + "-" * 50)
print("测试3: GPT-Audio 音频对话")
print("-" * 50)

try:
    completion = client.chat.completions.create(
        model="gpt-4o-audio-preview",
        modalities=["text", "audio"],
        audio={"voice": "alloy", "format": "wav"},
        messages=[
            {
                "role": "user",
                "content": "Say hello and introduce yourself as DOGU in one sentence."
            }
        ]
    )
    
    message = completion.choices[0].message
    
    # 获取文字
    if hasattr(message, 'audio') and message.audio:
        print(f"✅ 文字回复: {message.audio.transcript}")
        
        # 保存音频
        wav_bytes = base64.b64decode(message.audio.data)
        audio_path = "/home/shaolzr/Documents/DOGU/test_audio_gpt.wav"
        with open(audio_path, "wb") as f:
            f.write(wav_bytes)
        print(f"✅ 音频已保存到: {audio_path}")
    else:
        print(f"✅ 文字回复: {message.content}")
        
except Exception as e:
    print(f"❌ GPT-Audio错误: {e}")

print("\n" + "=" * 50)
print("测试完成!")
print("=" * 50)


