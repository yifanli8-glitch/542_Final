#!/usr/bin/env python3
"""
DOGU 语音助手模块 - openWakeWord 版本
使用 openWakeWord 进行本地唤醒词检测（iroi）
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
import numpy as np

# 尝试从配置文件读取
try:
    from config import (
        OPENAI_API_KEY, 
        TTS_VOICE, TTS_MODEL, STT_MODEL, GPT_AUDIO_MODEL,
        WAKE_RESPONSE, MIC_DEVICE_NAME
    )
    CONFIG_AVAILABLE = True
except ImportError:
    CONFIG_AVAILABLE = False
    OPENAI_API_KEY = None
    TTS_VOICE = "alloy"
    TTS_MODEL = "tts-1"
    STT_MODEL = "whisper-1"
    GPT_AUDIO_MODEL = "gpt-4o-audio-preview"
    WAKE_RESPONSE = "Which task do you want me to help with?"
    MIC_DEVICE_NAME = "hw:2,0"

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    print("Warning: openai not installed: pip install openai")

try:
    from openwakeword import Model
    OWW_AVAILABLE = True
except ImportError:
    OWW_AVAILABLE = False
    print("Warning: openwakeword not installed: pip install openwakeword")

from PyQt6.QtCore import QObject, pyqtSignal


class VoiceAssistant(QObject):
    """语音助手 - openWakeWord 版本"""
    
    # 信号
    wake_word_detected = pyqtSignal(str)
    speech_recognized = pyqtSignal(str)
    response_ready = pyqtSignal(str)
    speaking_finished = pyqtSignal()
    error_occurred = pyqtSignal(str)
    
    def __init__(self, api_key: str = None):
        super().__init__()
        
        # API Key
        self.api_key = api_key or OPENAI_API_KEY or os.getenv("OPENAI_API_KEY")
        
        if not self.api_key or self.api_key == "在这里填入你的API Key":
            print("Warning: Please set OPENAI_API_KEY in config.py")
            self.client = None
        else:
            self.client = OpenAI(api_key=self.api_key) if OPENAI_AVAILABLE else None
        
        # 配置
        self.tts_voice = TTS_VOICE
        self.tts_model = TTS_MODEL
        self.stt_model = STT_MODEL
        self.gpt_audio_model = GPT_AUDIO_MODEL
        self.wake_response = WAKE_RESPONSE
        
        # 音频参数
        self.sample_rate = 16000
        self.channels = 1
        self.record_seconds = 2
        
        # ALSA 设备名
        self.device_name = MIC_DEVICE_NAME if CONFIG_AVAILABLE else "hw:2,0"
        
        # 状态
        self.is_listening = False
        self.is_speaking = False
        self._app_instance = None  # 保存 QApplication 实例，用于退出
        
        # 子进程管理
        self._play_process = None
        self._record_process = None
        
        # openWakeWord 模型
        self.oww_model = None
        self.oww_threshold = 0.1  # 降低阈值到 0.1
        self._init_openwakeword()
        
        # 信号处理器
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def set_app_instance(self, app):
        """设置 QApplication 实例（用于测试模式下退出）"""
        self._app_instance = app
    
    def _init_openwakeword(self):
        """初始化 openWakeWord 模型"""
        if not OWW_AVAILABLE:
            print("Warning: openWakeWord not installed, cannot use local wake word detection")
            return
        
        try:
            # 确保基础模型已下载（openWakeWord 0.6.0+ 需要手动下载）
            try:
                import openwakeword.utils
                openwakeword.utils.download_models()
                print("Base models ready")
            except Exception as e:
                print(f"Warning: Error downloading base models (may already exist): {e}")
            
            # 自定义模型路径
            model_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "model")
            model_path = os.path.join(model_dir, "eyeroeee.onnx")
            
            if not os.path.exists(model_path):
                print(f"Warning: Custom model file not found: {model_path}")
                return
            
            # 加载模型
            self.oww_model = Model(
                wakeword_models=[model_path],
                inference_framework="onnx"
            )
            print(f"openWakeWord model loaded: {model_path}")
        except Exception as e:
            print(f"Error: Failed to load openWakeWord model: {e}")
            import traceback
            traceback.print_exc()
            self.oww_model = None
    
    def _signal_handler(self, signum, frame):
        """信号处理器"""
        print("\nReceived exit signal, cleaning up...")
        self.stop_listening()
        self._cleanup_processes()
        # 强制退出
        import sys
        import os
        os._exit(0)
    
    def _cleanup_processes(self):
        """清理所有子进程"""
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
    
    def _format_wake_word_display(self, detected_word: str = "iroi") -> str:
        """格式化唤醒词显示：{唤醒词}, iRoi"""
        # 由于 openWakeWord 检测到的是 "eyeroeee"（iroi），统一显示为 "Hi, iRoi"
        # 如果需要区分 hi/hey/hello，可以结合 Whisper 识别结果
        return "Hi, iRoi"
    
    def _is_english_text(self, text: str) -> bool:
        """检查文本是否为英文"""
        if not text:
            return False
        
        import string
        allowed_chars = string.ascii_letters + string.digits + string.punctuation + string.whitespace
        text_clean = ''.join(c for c in text if c in allowed_chars or c.isascii())
        
        if len(text_clean) < len(text) * 0.7:
            return False
        
        alpha_count = sum(1 for c in text if c.isalpha())
        ascii_alpha_count = sum(1 for c in text if c.isalpha() and c.isascii())
        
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
            print(f"Error: Recording error: {e}")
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
            print(f"Error: Failed to read WAV file: {e}")
            return b''
    
    def _wav_to_numpy(self, wav_path: str) -> np.ndarray:
        """将 WAV 文件转换为 numpy 数组（用于 openWakeWord）"""
        try:
            with wave.open(wav_path, 'rb') as wav_file:
                frames = wav_file.readframes(wav_file.getnframes())
                # 转换为 int16 numpy 数组
                audio_data = np.frombuffer(frames, dtype=np.int16)
                return audio_data
        except Exception as e:
            print(f"Error: Failed to convert WAV: {e}")
            return np.array([], dtype=np.int16)
    
    def _check_audio_energy(self, audio_data: bytes) -> float:
        """检查音频能量"""
        try:
            samples = struct.unpack(f'<{len(audio_data)//2}h', audio_data)
            energy = sum(abs(s) for s in samples) / len(samples) if samples else 0
            return energy
        except Exception as e:
            return 0
    
    # ═══════════════════════════════════════════
    # 语音转文字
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
            print(f"Error: Speech recognition error: {e}")
            return ""
    
    # ═══════════════════════════════════════════
    # GPT-Audio 对话
    # ═══════════════════════════════════════════
    
    def audio_chat_with_audio_input(self, audio_data: bytes, voice: str = "alloy") -> tuple:
        """使用 GPT-Audio 模型，音频输入 → 音频输出"""
        if not self.client:
            return ("Sorry, I'm not connected.", None)
        
        try:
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
            print(f"Error: Audio Chat error: {e}")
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
            print(f"Error: TTS error: {e}")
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
        """播放音频文件（可中断）"""
        try:
            if os.path.exists("/usr/bin/mpg123"):
                cmd = ['mpg123', '-q', path]
            elif os.path.exists("/usr/bin/ffplay"):
                cmd = ['ffplay', '-nodisp', '-autoexit', '-loglevel', 'quiet', path]
            else:
                print(f"Warning: Please install mpg123: sudo apt install mpg123")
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
                print(f"Error: Playback error: {e}")
        finally:
            self._play_process = None
    
    # ═══════════════════════════════════════════
    # 监听循环
    # ═══════════════════════════════════════════
    
    def start_listening(self, audio_mode: bool = True):
        """开始监听"""
        try:
            result = subprocess.run(['which', 'arecord'], capture_output=True, text=True)
            if result.returncode != 0:
                print("Error: arecord not installed, please install alsa-utils")
                return
        except Exception as e:
            print(f"Error: Cannot check arecord: {e}")
            return
        
        if self.is_listening:
            return
        
        if not self.oww_model:
            print("Warning: openWakeWord model not loaded, cannot use local wake word detection")
            print("   Please check: 1) openwakeword library is correctly installed")
            print("                 2) Base model files exist")
            print("                 3) Run: pip install --upgrade openwakeword")
            return
        
        self.is_listening = True
        thread = threading.Thread(target=self._listen_loop, daemon=True)
        thread.start()
    
    def stop_listening(self):
        """停止监听"""
        self.is_listening = False
        self._cleanup_processes()
    
    def _listen_loop(self):
        """监听循环 - 使用 openWakeWord 检测唤醒词"""
        try:
            print("=" * 50)
            print("🎤 ASR Subsystem Starting...")
            print(f"   Sound Card: {self.device_name}")
            print(f"   Sample Rate: {self.sample_rate} Hz")
            print(f"   Channels: {self.channels}")
            print(f"   Buffer Duration: {self.record_seconds} sec")
            print(f"   WakeWord Threshold: {self.oww_threshold}")
            print(f"   Energy Threshold: 300")
            print("=" * 50)
            
            if not self.client:
                print("Warning: OpenAI client not initialized")
                return
            
            if not self.oww_model:
                print("Warning: openWakeWord model not loaded, exiting listen loop")
                return
            
            print("✅ Listening... Say 'iroi' to wake up")
            
            is_awake = False
            
            while self.is_listening:
                # 检查中断
                if not self.is_listening:
                    break
                
                # 如果正在播放，跳过录音
                if self.is_speaking:
                    try:
                        time.sleep(0.1)
                    except KeyboardInterrupt:
                        break
                    continue
                
                # 录音
                try:
                    wav_path = self._record_alsa()
                except KeyboardInterrupt:
                    break
                
                if not self.is_listening:
                    break
                
                if wav_path is None:
                    try:
                        time.sleep(0.1)
                    except KeyboardInterrupt:
                        break
                    continue
                
                # 读取音频数据
                audio_data = self._read_wav_file(wav_path)
                energy = self._check_audio_energy(audio_data)
                
                if energy > 300:  # 有声音
                    print(f"🔊 Sound detected! (energy: {energy:.1f}, device: {self.device_name})")
                    
                    if not is_awake:
                        # 未唤醒：使用 openWakeWord 检测
                        audio_np = self._wav_to_numpy(wav_path)
                        if len(audio_np) > 0:
                            try:
                                prediction = self.oww_model.predict(audio_np)
                                
                                # 检查 eyeroeee (iroi) 的置信度
                                confidence = prediction.get("eyeroeee", 0.0)
                                
                                if confidence > self.oww_threshold:
                                    print(f"🔔 Wake word detected! (confidence: {confidence:.3f})")
                                    is_awake = True
                                    
                                    # 格式化显示
                                    wake_display = self._format_wake_word_display("iroi")
                                    self.wake_word_detected.emit(wake_display)
                                    self.response_ready.emit(self.wake_response)
                                    
                                    # 播放唤醒回复
                                    self.speak(self.wake_response)
                                    print("Waiting for user input...")
                                    
                                    # 等待播放完成
                                    while self.is_speaking and self.is_listening:
                                        try:
                                            time.sleep(0.1)
                                        except KeyboardInterrupt:
                                            break
                            except Exception as e:
                                print(f"Warning: openWakeWord detection error: {e}")
                    else:
                        # 已唤醒，处理用户的第一句话
                        print("Recognizing user input...")
                        user_text = self.transcribe_audio(wav_path)
                        if user_text:
                            print(f"User said: {user_text}")
                            self.speech_recognized.emit(user_text)
                            
                            # 检查是否为英文
                            if not self._is_english_text(user_text):
                                print("Warning: Non-English content detected, may be noise or unclear")
                                fixed_response = "Which task do you want me to help with?"
                                print(f"🤖 DOGU: {fixed_response}")
                                self.response_ready.emit(fixed_response)
                                
                                self.is_speaking = True
                                self.speak(fixed_response)
                                while self.is_speaking and self.is_listening:
                                    try:
                                        time.sleep(0.1)
                                    except KeyboardInterrupt:
                                        break
                                self.is_speaking = False
                                self.speaking_finished.emit()
                                
                                print("Conversation completed, stopping listening")
                                self.stop_listening()
                                # 退出程序（测试模式下）
                                if self._app_instance:
                                    from PyQt6.QtCore import QTimer
                                    QTimer.singleShot(100, self._app_instance.quit)
                                break
                        
                        # 读取 WAV 文件为 bytes
                        with open(wav_path, 'rb') as f:
                            wav_data = f.read()
                        
                        print("Sending user input to GPT-Audio...")
                        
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
                            try:
                                self._play_audio(audio_path)
                            except KeyboardInterrupt:
                                print("\nPlayback interrupted")
                                self.is_speaking = False
                                raise
                            os.unlink(audio_path)
                            self.is_speaking = False
                            self.speaking_finished.emit()
                        
                        # 回复完成后停止监听
                        print("Conversation completed, stopping listening")
                        self.stop_listening()
                        # 退出程序（测试模式下）
                        if self._app_instance:
                            from PyQt6.QtCore import QTimer
                            QTimer.singleShot(100, self._app_instance.quit)
                        break
                
                # 清理临时文件
                if os.path.exists(wav_path):
                    os.unlink(wav_path)
            
        except KeyboardInterrupt:
            print("\nListening interrupted")
            # 不重新抛出，直接退出循环
        except Exception as e:
            print(f"Error: Listening error: {e}")
            import traceback
            traceback.print_exc()
        finally:
            self.is_listening = False


# ═══════════════════════════════════════════
# 测试
# ═══════════════════════════════════════════
if __name__ == "__main__":
    print("=" * 50)
    print("DOGU Voice Assistant Test (openWakeWord version)")
    print("=" * 50)
    
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("\nWarning: Please set API Key first:")
        print("   export OPENAI_API_KEY='sk-...'")
        exit(1)
    
    from PyQt6.QtWidgets import QApplication
    import sys
    
    app = QApplication(sys.argv)
    
    assistant = VoiceAssistant()
    assistant.set_app_instance(app)  # 设置 app 实例，用于退出
    
    # 开始监听
    print("\nStarting to listen, say 'iroi' to test wake word...")
    assistant.start_listening()
    
    try:
        sys.exit(app.exec())
    except KeyboardInterrupt:
        print("\nProgram interrupted")
        assistant.stop_listening()
        app.quit()
        import os
        os._exit(0)
