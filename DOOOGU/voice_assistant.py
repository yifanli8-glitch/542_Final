#!/usr/bin/env python3
"""
DOGU 语音助手模块 - 简化版
核心功能：
1. 唤醒词检测
2. 播放唤醒回复
3. 用户输入 → GPT-Audio → AI回复
4. 停止监听

支持 Ctrl+C 正常退出
"""

import os
import wave
import threading
import tempfile
import subprocess
import signal
import time
import base64
import struct
import re

# 尝试从配置文件读取
try:
    from config import (
        OPENAI_API_KEY, 
        TTS_VOICE, TTS_MODEL, STT_MODEL, GPT_AUDIO_MODEL,
        WAKE_WORDS, WAKE_RESPONSE, MIC_DEVICE_NAME
    )
    CONFIG_AVAILABLE = True
except ImportError:
    CONFIG_AVAILABLE = False
    OPENAI_API_KEY = None
    TTS_VOICE = "alloy"
    TTS_MODEL = "tts-1"
    STT_MODEL = "whisper-1"
    GPT_AUDIO_MODEL = "gpt-4o-audio-preview"
    WAKE_WORDS = ["hi", "hey", "hello", "hi dogu", "hey dogu", "hello dogu"]
    WAKE_RESPONSE = "Hi! How can I help you today!"
    MIC_DEVICE_NAME = "hw:2,0"

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    print("⚠️ openai 未安装: pip install openai")

from PyQt6.QtCore import QObject, pyqtSignal


class VoiceAssistant(QObject):
    """语音助手 - 简化版"""
    
    # 信号 - 用于与UI交互
    wake_word_detected = pyqtSignal(str)     # 检测到唤醒词
    speech_recognized = pyqtSignal(str)     # 识别到的文字
    response_ready = pyqtSignal(str)          # 回复文字
    speaking_finished = pyqtSignal()
    error_occurred = pyqtSignal(str)
    
    def __init__(self, api_key: str = None):
        super().__init__()
        
        # API Key
        self.api_key = api_key or OPENAI_API_KEY or os.getenv("OPENAI_API_KEY")
        
        if not self.api_key or self.api_key == "在这里填入你的API Key":
            print("⚠️ 请在 config.py 中设置 OPENAI_API_KEY")
            self.client = None
        else:
            self.client = OpenAI(api_key=self.api_key) if OPENAI_AVAILABLE else None
        
        # 配置
        self.tts_voice = TTS_VOICE
        self.tts_model = TTS_MODEL
        self.stt_model = STT_MODEL
        self.gpt_audio_model = GPT_AUDIO_MODEL
        
        # 唤醒词设置
        self.wake_words = [w.lower() for w in WAKE_WORDS]
        self.wake_response = WAKE_RESPONSE
        
        # 唤醒词正则表达式
        self.wake_pattern_en_simple = re.compile(
            r'^(hi|hey|hello|hei|hai)[\s,\.\!]*$',
            re.IGNORECASE
        )
        self.wake_pattern_en_full = re.compile(
            r'(hi|hey|hello|hei|hai)[\s,\.\!]*'
            r'(do+g+[uoiy]*|dog\s*you|doo+g[uoiy]*|dogg?[yiou]+|dogi)',
            re.IGNORECASE
        )
        
        # 音频参数
        self.sample_rate = 16000
        self.channels = 1
        self.record_seconds = 2
        
        # ALSA 设备名
        self.device_name = MIC_DEVICE_NAME if CONFIG_AVAILABLE else "hw:2,0"
        
        # 状态
        self.is_listening = False
        self.is_speaking = False
        
        # 子进程管理（用于中断）
        self._play_process = None
        self._record_process = None
        
        # 注册信号处理器
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """信号处理器 - 清理资源并退出"""
        print("\n🛑 收到退出信号，正在清理...")
        self.stop_listening()
        self._cleanup_processes()
        os._exit(0)
    
    def _cleanup_processes(self):
        """清理所有子进程"""
        # 清理播放进程
        if self._play_process:
            try:
                if hasattr(os, 'setsid'):
                    try:
                        os.killpg(os.getpgid(self._play_process.pid), signal.SIGTERM)
                    except:
                        self._play_process.terminate()
                else:
                    self._play_process.terminate()
                self._play_process.wait(timeout=1)
            except:
                pass
            self._play_process = None
        
        # 清理录音进程
        if self._record_process:
            try:
                if hasattr(os, 'setsid'):
                    try:
                        os.killpg(os.getpgid(self._record_process.pid), signal.SIGTERM)
                    except:
                        self._record_process.terminate()
                else:
                    self._record_process.terminate()
                self._record_process.wait(timeout=1)
            except:
                pass
            self._record_process = None
    
    def check_wake_word(self, text: str) -> bool:
        """检查是否包含唤醒词"""
        if not text:
            return False
        
        text = text.strip()
        
        # 检查简单的唤醒词（单独的 hi/hey/hello）
        if self.wake_pattern_en_simple.search(text):
            return True
        
        # 检查完整的唤醒词（hi dogu 等）
        if self.wake_pattern_en_full.search(text):
            return True
        
        # 检查是否匹配唤醒词列表
        text_lower = text.lower().strip()
        for wake_word in self.wake_words:
            if text_lower == wake_word.lower() or wake_word.lower() in text_lower:
                return True
        
        return False
    
    def _format_wake_word_display(self, text: str) -> str:
        """格式化唤醒词显示文本：{唤醒词}, iRoi"""
        if not text:
            return "Hi, iRoi"  # 默认值
        
        text_lower = text.lower().strip()
        
        # 提取唤醒词（hi/hey/hello）
        # 按优先级检查：hello > hey > hi（因为 hello 包含 he，需要先检查）
        if text_lower.startswith('hello') or text_lower == 'hello':
            wake_word = 'Hello'
        elif text_lower.startswith('hey') or text_lower == 'hey':
            wake_word = 'Hey'
        elif text_lower.startswith('hi') or text_lower == 'hi':
            wake_word = 'Hi'
        else:
            # 检查是否包含这些词
            if 'hello' in text_lower:
                wake_word = 'Hello'
            elif 'hey' in text_lower:
                wake_word = 'Hey'
            elif 'hi' in text_lower:
                wake_word = 'Hi'
            else:
                # 如果没有匹配到，使用第一个单词的首字母大写
                first_word = text.split()[0] if text.split() else 'Hi'
                wake_word = first_word.capitalize()
        
        return f"{wake_word}, iRoi"
    
    def _is_english_text(self, text: str) -> bool:
        """检查文本是否为英文（或主要是英文）"""
        if not text:
            return False
        
        # 移除常见标点符号和空格
        import string
        allowed_chars = string.ascii_letters + string.digits + string.punctuation + string.whitespace
        text_clean = ''.join(c for c in text if c in allowed_chars or c.isascii())
        
        # 如果清理后的文本长度小于原文本的70%，说明包含大量非ASCII字符
        if len(text_clean) < len(text) * 0.7:
            return False
        
        # 检查是否主要是英文字母
        alpha_count = sum(1 for c in text if c.isalpha())
        ascii_alpha_count = sum(1 for c in text if c.isalpha() and c.isascii())
        
        # 如果非ASCII字母超过30%，认为不是英文
        if alpha_count > 0 and (alpha_count - ascii_alpha_count) / alpha_count > 0.3:
            return False
        
        return True
    
    # ═══════════════════════════════════════════
    # 录音功能
    # ═══════════════════════════════════════════
    
    def _record_alsa(self, duration: float = None) -> str:
        """使用 ALSA arecord 录音"""
        if duration is None:
            duration = self.record_seconds
        
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
            temp_file = f.name
        
        try:
            cmd = [
                'arecord',
                '-D', self.device_name,
                '-f', 'S16_LE',
                '-r', str(self.sample_rate),
                '-c', str(self.channels),
                '-d', str(int(duration)),
                temp_file
            ]
            
            try:
                preexec_fn = os.setsid
            except AttributeError:
                preexec_fn = None
            
            self._record_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                preexec_fn=preexec_fn
            )
            
            try:
                stdout, stderr = self._record_process.communicate(timeout=int(duration) + 2)
                
                if self._record_process.returncode != 0:
                    if os.path.exists(temp_file):
                        os.unlink(temp_file)
                    return None
                
                return temp_file
                
            except subprocess.TimeoutExpired:
                if preexec_fn:
                    try:
                        os.killpg(os.getpgid(self._record_process.pid), signal.SIGTERM)
                    except:
                        self._record_process.terminate()
                else:
                    self._record_process.terminate()
                self._record_process.wait(timeout=1)
                if os.path.exists(temp_file):
                    os.unlink(temp_file)
                return None
                
        except KeyboardInterrupt:
            if self._record_process:
                try:
                    if preexec_fn:
                        os.killpg(os.getpgid(self._record_process.pid), signal.SIGTERM)
                    else:
                        self._record_process.terminate()
                    self._record_process.wait(timeout=1)
                except:
                    pass
            if os.path.exists(temp_file):
                os.unlink(temp_file)
            return None
        except Exception as e:
            print(f"❌ 录音错误: {e}")
            if os.path.exists(temp_file):
                os.unlink(temp_file)
            return None
        finally:
            self._record_process = None
    
    def _read_wav_file(self, wav_path: str) -> bytes:
        """读取 WAV 文件并返回原始 PCM 数据"""
        try:
            with wave.open(wav_path, 'rb') as wav_file:
                frames = wav_file.readframes(wav_file.getnframes())
                return frames
        except Exception as e:
            print(f"❌ 读取 WAV 文件错误: {e}")
            return b''
    
    def _check_audio_energy(self, audio_data: bytes) -> float:
        """检查音频能量（用于 VAD）"""
        try:
            samples = struct.unpack(f'<{len(audio_data)//2}h', audio_data)
            energy = sum(abs(s) for s in samples) / len(samples) if samples else 0
            return energy
        except Exception as e:
            return 0
    
    # ═══════════════════════════════════════════
    # 语音转文字（用于唤醒词检测）
    # ═══════════════════════════════════════════
    
    def transcribe_audio(self, audio_file_path: str) -> str:
        """语音转文字（仅英语）"""
        if not self.client:
            return ""
        
        try:
            with open(audio_file_path, 'rb') as audio_file:
                transcript = self.client.audio.transcriptions.create(
                    model=self.stt_model,
                    file=audio_file,
                    language="en"  # 只识别英语
                )
            return transcript.text.strip()
        except Exception as e:
            print(f"❌ 语音识别错误: {e}")
            return ""
    
    # ═══════════════════════════════════════════
    # GPT-Audio 对话
    # ═══════════════════════════════════════════
    
    def audio_chat_with_audio_input(self, audio_data: bytes, voice: str = "alloy") -> tuple:
        """使用 GPT-Audio 模型，音频输入 → 音频输出"""
        if not self.client:
            return ("Sorry, I'm not connected.", None)
        
        try:
            # 将音频数据转为 base64
            encoded_audio = base64.b64encode(audio_data).decode('utf-8')
            
            completion = self.client.chat.completions.create(
                model=self.gpt_audio_model,
                modalities=["text", "audio"],
                audio={"voice": voice, "format": "wav"},
                messages=[
                    {
                        "role": "system",
                        "content": "You are DOGU, a friendly robot assistant. Keep responses brief."
                    },
                    {
                        "role": "user",
                        "content": [{
                            "type": "input_audio",
                            "input_audio": {
                                "data": encoded_audio,
                                "format": "wav"
                            }
                        }]
                    }
                ]
            )
            
            # 解析回复
            text_response = ""
            audio_bytes = None
            
            message = completion.choices[0].message
            
            if hasattr(message, 'audio') and message.audio:
                audio_bytes = base64.b64decode(message.audio.data)
                text_response = message.audio.transcript or ""
            
            if not text_response and hasattr(message, 'content'):
                text_response = message.content or ""
            
            return (text_response, audio_bytes)
            
        except Exception as e:
            print(f"❌ Audio Chat 错误: {e}")
            return ("Sorry, I encountered an error.", None)
    
    # ═══════════════════════════════════════════
    # 文字转语音和播放
    # ═══════════════════════════════════════════
    
    def text_to_speech(self, text: str, voice: str = "alloy") -> str:
        """文字转语音"""
        if not self.client:
            return ""
        
        try:
            response = self.client.audio.speech.create(
                model=self.tts_model,
                voice=voice or self.tts_voice,
                input=text
            )
            
            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
                output_path = f.name
            
            response.stream_to_file(output_path)
            return output_path
            
        except Exception as e:
            print(f"❌ TTS错误: {e}")
            return ""
    
    def speak(self, text: str, voice: str = "alloy"):
        """播放语音（非阻塞）"""
        thread = threading.Thread(target=self._speak_sync, args=(text, voice), daemon=True)
        thread.start()
    
    def _speak_sync(self, text: str, voice: str):
        """播放语音（同步）"""
        self.is_speaking = True
        
        try:
            audio_path = self.text_to_speech(text, voice)
            if audio_path:
                self._play_audio(audio_path)
                os.unlink(audio_path)
        finally:
            self.is_speaking = False
            self.speaking_finished.emit()
    
    def _play_audio(self, path: str):
        """播放音频文件（非阻塞，可中断）"""
        try:
            # 使用 Popen 以便可以中断
            if os.path.exists("/usr/bin/mpg123"):
                cmd = ['mpg123', '-q', path]
            elif os.path.exists("/usr/bin/ffplay"):
                cmd = ['ffplay', '-nodisp', '-autoexit', '-loglevel', 'quiet', path]
            else:
                print(f"⚠️ 请安装 mpg123: sudo apt install mpg123")
                return
            
            try:
                preexec_fn = os.setsid
            except AttributeError:
                preexec_fn = None
            
            self._play_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                preexec_fn=preexec_fn
            )
            
            # 等待播放完成，但可以中断
            try:
                self._play_process.wait()
            except KeyboardInterrupt:
                if self._play_process:
                    try:
                        if preexec_fn:
                            os.killpg(os.getpgid(self._play_process.pid), signal.SIGTERM)
                        else:
                            self._play_process.terminate()
                        self._play_process.wait(timeout=1)
                    except:
                        pass
                raise
            
        except Exception as e:
            if "KeyboardInterrupt" not in str(type(e)):
                print(f"❌ 播放错误: {e}")
        finally:
            self._play_process = None
    
    # ═══════════════════════════════════════════
    # 监听循环
    # ═══════════════════════════════════════════
    
    def start_listening(self, audio_mode: bool = True):
        """
        开始监听
        
        参数:
            audio_mode: 是否使用纯音频模式（现在只支持音频模式，此参数为兼容性保留）
        """
        # 检查 arecord
        try:
            result = subprocess.run(['which', 'arecord'], capture_output=True, text=True)
            if result.returncode != 0:
                print("❌ arecord 未安装，请安装 alsa-utils")
                return
        except Exception as e:
            print(f"❌ 无法检查 arecord: {e}")
            return
        
        if self.is_listening:
            return
        
        self.is_listening = True
        thread = threading.Thread(target=self._listen_loop, daemon=True)
        thread.start()
    
    def stop_listening(self):
        """停止监听"""
        self.is_listening = False
        self._cleanup_processes()
    
    def _listen_loop(self):
        """监听循环 - 核心流程"""
        try:
            print(f"🎤 使用 ALSA 设备: {self.device_name}")
            if not self.client:
                print("⚠️ OpenAI 客户端未初始化")
                return
            print("🎤 监听中... 说 'Hi' 来唤醒")
            
            is_awake = False
            
            while self.is_listening:
                # 如果正在播放，跳过录音
                if self.is_speaking:
                    time.sleep(0.1)
                    continue
                
                # 录音
                wav_path = self._record_alsa()
                
                if not self.is_listening:
                    break
                
                if wav_path is None:
                    time.sleep(0.1)
                    continue
                
                # 读取音频数据
                audio_data = self._read_wav_file(wav_path)
                
                # 检测是否有声音
                energy = self._check_audio_energy(audio_data)
                
                if energy > 300:  # 有声音
                    print(f"🔊 检测到声音! (能量: {energy:.1f})")
                    
                    if not is_awake:
                        # 未唤醒：检测唤醒词
                        print("📤 发送到 OpenAI 识别...")
                        text = self.transcribe_audio(wav_path)
                        if text:
                            print(f"📝 识别: {text}")
                            
                            # 检测唤醒词
                            if self.check_wake_word(text):
                                print(f"🔔 唤醒词检测到! (识别: {text})")
                                is_awake = True
                                # 格式化唤醒词显示：{唤醒词}, iRoi
                                wake_display = self._format_wake_word_display(text)
                                self.wake_word_detected.emit(wake_display)
                                self.response_ready.emit(self.wake_response)
                                
                                # 播放唤醒回复
                                self.speak(self.wake_response)
                                print("🎤 等待用户说话...")
                                
                                # 等待播放完成
                                while self.is_speaking and self.is_listening:
                                    time.sleep(0.1)
                    else:
                        # 已唤醒，处理用户的第一句话
                        # 先识别文字（用于UI显示）
                        print("📤 识别用户输入...")
                        user_text = self.transcribe_audio(wav_path)
                        if user_text:
                            print(f"📝 用户说: {user_text}")
                            self.speech_recognized.emit(user_text)
                            
                            # 检查是否为英文，如果不是，给出固定回复
                            if not self._is_english_text(user_text):
                                print("⚠️ 识别到非英文内容，可能是噪音或未听清")
                                fixed_response = "Which task do you want me to help with?"
                                print(f"🤖 DOGU: {fixed_response}")
                                self.response_ready.emit(fixed_response)
                                
                                # 播放固定回复
                                self.is_speaking = True
                                self.speak(fixed_response)
                                # 等待播放完成
                                while self.is_speaking and self.is_listening:
                                    time.sleep(0.1)
                                self.is_speaking = False
                                self.speaking_finished.emit()
                                
                                # 回复完成后停止监听
                                print("✅ 对话完成，停止监听")
                                self.stop_listening()
                                break
                        
                        # 如果是英文，正常处理
                        # 读取 WAV 文件为 bytes
                        with open(wav_path, 'rb') as f:
                            wav_data = f.read()
                        
                        print("🎙️ 发送用户输入到 GPT-Audio...")
                        
                        # GPT-Audio 对话
                        text_response, audio_bytes = self.audio_chat_with_audio_input(wav_data, self.tts_voice)
                        
                        if audio_bytes:
                            print(f"🤖 DOGU: {text_response}")
                            self.response_ready.emit(text_response)
                            
                            # 保存并播放音频
                            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                                f.write(audio_bytes)
                                audio_path = f.name
                            
                            self.is_speaking = True
                            self._play_audio(audio_path)
                            os.unlink(audio_path)
                            self.is_speaking = False
                            self.speaking_finished.emit()
                        
                        # 回复完成后停止监听
                        print("✅ 对话完成，停止监听")
                        self.stop_listening()
                        break
                
                # 清理临时文件
                if os.path.exists(wav_path):
                    os.unlink(wav_path)
            
        except KeyboardInterrupt:
            print("\n🛑 监听被中断")
        except Exception as e:
            print(f"❌ 监听错误: {e}")
            import traceback
            traceback.print_exc()
        finally:
            self.is_listening = False


# ═══════════════════════════════════════════
# 测试
# ═══════════════════════════════════════════
if __name__ == "__main__":
    print("=" * 50)
    print("DOGU 语音助手测试")
    print("=" * 50)
    
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("\n⚠️ 请先设置 API Key:")
        print("   export OPENAI_API_KEY='sk-...'")
        exit(1)
    
    from PyQt6.QtWidgets import QApplication
    import sys
    
    app = QApplication(sys.argv)
    
    assistant = VoiceAssistant()
    
    # 开始监听
    print("\n🎤 开始监听，说 'Hi' 测试唤醒...")
    assistant.start_listening()
    
    sys.exit(app.exec())
