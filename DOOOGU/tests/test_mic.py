#!/usr/bin/env python3
"""测试麦克风和语音识别"""

import os
import sys

# 加载 API Key
try:
    from config import OPENAI_API_KEY
    os.environ["OPENAI_API_KEY"] = OPENAI_API_KEY
    print(f"✅ API Key: {OPENAI_API_KEY[:8]}...")
except:
    print("❌ 无法加载 config.py")
    sys.exit(1)

try:
    import pyaudio
    print("✅ pyaudio 已安装")
except ImportError:
    print("❌ pyaudio 未安装")
    sys.exit(1)

try:
    from openai import OpenAI
    print("✅ openai 已安装")
except ImportError:
    print("❌ openai 未安装")
    sys.exit(1)

import wave
import tempfile
import struct

# 录音参数
RATE = 16000
CHANNELS = 1
CHUNK = 1024
RECORD_SECONDS = 4

print("\n" + "=" * 50)
print("🎤 开始录音 4 秒，请说 'Hi DOGU'...")
print("=" * 50 + "\n")

# 录音
p = pyaudio.PyAudio()
stream = p.open(format=pyaudio.paInt16, channels=CHANNELS, rate=RATE, input=True, frames_per_buffer=CHUNK)

frames = []
for i in range(int(RATE / CHUNK * RECORD_SECONDS)):
    data = stream.read(CHUNK, exception_on_overflow=False)
    frames.append(data)
    # 显示音量
    samples = struct.unpack(f'<{len(data)//2}h', data)
    energy = sum(abs(s) for s in samples) / len(samples)
    bar = "█" * int(energy / 100)
    print(f"\r音量: {energy:6.0f} {bar[:50]}", end="", flush=True)

stream.stop_stream()
stream.close()
p.terminate()

print("\n\n✅ 录音完成！")

# 检测能量
audio_data = b''.join(frames)
samples = struct.unpack(f'<{len(audio_data)//2}h', audio_data)
avg_energy = sum(abs(s) for s in samples) / len(samples)
print(f"📊 平均音量: {avg_energy:.0f} (阈值: 500)")

if avg_energy < 500:
    print("⚠️ 音量太小！请大声说话或检查麦克风")
else:
    print("✅ 音量正常")

# 保存 WAV 文件
with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
    wav_path = f.name
    with wave.open(f, 'wb') as wav:
        wav.setnchannels(CHANNELS)
        wav.setsampwidth(2)
        wav.setframerate(RATE)
        wav.writeframes(audio_data)

print(f"\n🔄 正在发送到 OpenAI 识别...")

# 发送到 Whisper
client = OpenAI()
try:
    with open(wav_path, 'rb') as audio_file:
        transcript = client.audio.transcriptions.create(
            model="whisper-1",
            file=audio_file,
            language="en"
        )
    
    text = transcript.text.strip()
    print(f"\n📝 识别结果: \"{text}\"")
    
    # 模糊匹配唤醒词
    import re
    wake_pattern = re.compile(
        r'(hi|hey|hello|hei|hai)[\s,\.]*'
        r'(do+g+[uo]+|dog\s*you|doo+gu+|dogg?[oui]+)',
        re.IGNORECASE
    )
    
    if wake_pattern.search(text):
        print("🎉 唤醒词检测成功！(模糊匹配)")
    else:
        print("❌ 未检测到唤醒词")
        print("   请确保清晰地说 'Hi DOGU'")
        
except Exception as e:
    print(f"❌ API 错误: {e}")

# 清理
os.unlink(wav_path)
print("\n测试完成！")

