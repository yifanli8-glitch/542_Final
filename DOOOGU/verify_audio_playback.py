#!/usr/bin/env python3
"""
独立脚本：验证 Docker/本机环境下音频能否播放。
不依赖现有业务代码，仅检测 aplay / mpg123 / ffmpeg 并播放一段测试音。
用法: python verify_audio_playback.py
"""
import math
import os
import subprocess
import sys
import tempfile
import wave


def check_tool(name: str, path: str) -> bool:
    if os.path.isfile(path):
        print(f"  ✅ {name}: {path}")
        return True
    print(f"  ❌ {name}: 未找到 ({path})")
    return False


def make_test_wav(path: str, freq: float = 440.0, duration_sec: float = 0.3, sample_rate: int = 44100) -> None:
    """生成一段短促的 440Hz 测试 WAV（仅用标准库）。"""
    n = int(sample_rate * duration_sec)
    with wave.open(path, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)  # 16-bit
        wav.setframerate(sample_rate)
        for i in range(n):
            t = i / sample_rate
            # 简单正弦，小幅衰减避免爆音
            val = int(8000 * math.sin(2 * math.pi * freq * t) * (1 - i / n))
            val = max(-32768, min(32767, val))
            wav.writeframes(val.to_bytes(2, "little", signed=True))


def run(cmd: list, description: str, show_stderr_on_fail: bool = True) -> bool:
    try:
        r = subprocess.run(
            cmd,
            capture_output=True,
            timeout=10,
            text=True,
        )
        if r.returncode != 0:
            print(f"  ❌ {description}: exit code {r.returncode}")
            if show_stderr_on_fail and r.stderr and r.stderr.strip():
                for line in r.stderr.strip().splitlines():
                    print(f"      {line}")
            return False
        print(f"  ✅ {description}")
        return True
    except (FileNotFoundError, subprocess.TimeoutExpired) as e:
        print(f"  ❌ {description}: {e}")
        return False


def main() -> int:
    print("=" * 50)
    print("音频播放验证 (verify_audio_playback)")
    print("=" * 50)

    # 1. 检查工具是否存在
    print("\n[1] 检查播放/转码工具:")
    aplay_ok = check_tool("aplay", "/usr/bin/aplay")
    mpg123_ok = check_tool("mpg123", "/usr/bin/mpg123")
    ffmpeg_ok = check_tool("ffmpeg", "/usr/bin/ffmpeg")
    ffplay_ok = check_tool("ffplay", "/usr/bin/ffplay")

    if not aplay_ok:
        print("\n⚠️ 缺少 aplay，无法播放 WAV。请安装 alsa-utils。")
        return 1
    if not mpg123_ok:
        print("\n⚠️ 缺少 mpg123，无法播放 MP3。请安装 mpg123。")
        return 1

    # 1b. 列出 ALSA 播放设备（便于排查 Docker 下「无 default 设备」问题）
    print("\n[1b] ALSA 播放设备 (aplay -l):")
    r = subprocess.run(["aplay", "-l"], capture_output=True, text=True, timeout=5)
    if r.returncode == 0 and r.stdout.strip():
        for line in r.stdout.strip().splitlines():
            print(f"      {line}")
    else:
        if r.stderr and r.stderr.strip():
            print(f"      (aplay -l 失败) {r.stderr.strip()}")
        else:
            print("      (无可用声卡或 aplay -l 无输出)")

    # 2. 生成测试 WAV
    print("\n[2] 生成测试 WAV (440Hz, 0.3s)...")
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        wav_path = f.name
    try:
        make_test_wav(wav_path)
        print("  ✅ 已生成:", wav_path)
    except Exception as e:
        print("  ❌ 生成失败:", e)
        return 1

    # 3. 用 aplay 播放 WAV（先试 default，失败则试指定设备 plughw:N,0）
    print("\n[3] 使用 aplay 播放 WAV...")
    alsa_device = None  # 记录可用的 ALSA 设备，供 mpg123 使用
    aplay_played = run(["aplay", "-q", wav_path], "aplay 播放 WAV (default)")
    if aplay_played:
        alsa_device = "default"
    if not aplay_played:
        for card in [0, 1, 2]:
            dev = f"plughw:{card},0"
            if run(["aplay", "-q", "-D", dev, wav_path], f"aplay 播放 WAV (-D {dev})", show_stderr_on_fail=False):
                aplay_played = True
                alsa_device = dev
                break
    if not aplay_played:
        print("  💡 若在 Docker 内运行：请确认已挂载声卡，例如 docker-compose 中 volumes 有 /dev 或 --device /dev/snd")
        os.unlink(wav_path)
        return 1
    print(f"  💡 当前可用 ALSA 设备: {alsa_device}（mpg123 将使用此设备）")

    # 3b. 用 espeak-ng / espeak 说一句话（TTS），再播放
    tts_sentence = "Hello. This is the audio verification. Can you hear me?"
    espeak_bin = None
    for p in ["/usr/bin/espeak-ng", "/usr/bin/espeak"]:
        if os.path.isfile(p):
            espeak_bin = p
            break
    if espeak_bin:
        print("\n[3b] TTS 说一句话 (espeak)...")
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            tts_wav = f.name
        # -w out.wav 生成 WAV，-v en 英文
        if subprocess.run(
            [espeak_bin, "-w", tts_wav, "-v", "en", tts_sentence],
            capture_output=True,
            timeout=15,
        ).returncode == 0 and os.path.getsize(tts_wav) > 0:
            if alsa_device == "default":
                run(["aplay", "-q", tts_wav], "播放 TTS 语音")
            else:
                run(["aplay", "-q", "-D", alsa_device, tts_wav], "播放 TTS 语音")
            os.unlink(tts_wav)
        else:
            if os.path.exists(tts_wav):
                os.unlink(tts_wav)
            print("  ⚠️ TTS 生成 WAV 失败，跳过")
    else:
        print("\n[3b] 跳过 TTS（未安装 espeak-ng，可选: apt install espeak-ng）")

    # 4. 用 ffmpeg 转成 MP3（若存在）
    mp3_path = wav_path.replace(".wav", ".mp3")
    if ffmpeg_ok:
        print("\n[4] 使用 ffmpeg 将 WAV 转为 MP3...")
        if not run(
            ["ffmpeg", "-y", "-i", wav_path, "-acodec", "libmp3lame", "-q:a", "4", mp3_path],
            "ffmpeg 转 MP3",
        ):
            os.unlink(wav_path)
            return 1

        # 5. 用 mpg123 播放 MP3（强制走 ALSA，并指定与 aplay 相同的设备，避免 JACK 导致崩溃）
        print("\n[5] 使用 mpg123 播放 MP3...")
        mpg123_cmd = ["mpg123", "-q", "-o", "alsa", "-a", alsa_device, mp3_path]
        if not run(mpg123_cmd, "mpg123 播放 MP3"):
            os.unlink(wav_path)
            os.unlink(mp3_path)
            return 1

        # 6. 可选：用 ffplay 播放 MP3
        if ffplay_ok:
            print("\n[6] 使用 ffplay 播放 MP3 (无窗口)...")
            run(
                ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", mp3_path],
                "ffplay 播放 MP3",
            )
        else:
            print("\n[6] 跳过 ffplay（未安装）")

        if os.path.exists(mp3_path):
            os.unlink(mp3_path)
    else:
        print("\n[4] 跳过 MP3 转换与播放（未安装 ffmpeg）")

    os.unlink(wav_path)
    print("\n" + "=" * 50)
    print("✅ 音频播放验证通过（至少 aplay 可用，MP3 依赖 mpg123/ffmpeg）")
    print("=" * 50)
    return 0


if __name__ == "__main__":
    sys.exit(main())
