#!/usr/bin/env python3
"""
DOGU 语音助手 - RAG 版本 (方案 A)
流程：语音输入 → STT → 命令解析/RAG → ROS/TTS → 执行/语音输出
"""

import os
import base64
import struct
import time
import tempfile
import subprocess
import signal
from pathlib import Path
from voice_assistant_oww import VoiceAssistant as BaseVoiceAssistant

# 导入命令解析和 ROS 模块
try:
    from command_parser import parse_command
    COMMAND_PARSER_AVAILABLE = True
except ImportError:
    COMMAND_PARSER_AVAILABLE = False

try:
    from ros_command import get_commander, navigate_to, move_to_user, stop
    ROS_COMMAND_AVAILABLE = True
except ImportError:
    ROS_COMMAND_AVAILABLE = False


class VoiceAssistantRAG(BaseVoiceAssistant):
    """带知识库和图片支持的语音助手"""
    
    def __init__(self, api_key: str = None, docs_dir: str = None):
        super().__init__(api_key)
        
        # GPT-4o 模型（支持视觉）
        self.chat_model = "gpt-4o"
        
        # 用户输入的录音时间（秒），比唤醒词检测更长
        self.user_record_seconds = 12
        
        # 静音检测参数
        self.silence_threshold = 100  # 静音阈值
        self.silence_duration = 1.5   # 静音持续时间（秒）才算说完
        
        # 加载知识库文档
        self.docs_context = self._load_documents(docs_dir)
        
        # 当前对话的图片（可选）
        self.current_images = []
        
        # 初始化 ROS Commander（懒加载）
        self._ros_commander = None
        
        self.base_prompt = """\
You are IROI, a lab teaching assistant robot for a Sensor and Circuit course.
Always respond in English regardless of what language the student uses.

Answering policy:
- When the knowledge base contains relevant information, use it as your primary source.
- When the knowledge base does not cover the topic, answer from your own knowledge honestly. \
Do not refuse just because the knowledge base is silent.
- Do not invent lab procedures, wiring steps, or safety rules. \
If you are unsure about a specific lab detail, say so.
- For complex or troubleshooting questions, guide step by step (1, 2, 3…).

Style:
- Be concise and clear, like a friendly lab TA talking to a student.
- Short sentences. Use structure when helpful.
- Do not start with "Yes," "No," or meta-commentary about the knowledge base.
- Go straight to the answer.
"""
    
    def _load_documents(self, docs_dir: str = None) -> str:
        """加载 TechRAG/docs/ 下的所有 markdown 文件"""
        if docs_dir:
            docs_path = Path(docs_dir)
        else:
            docs_path = Path(__file__).parent / "TechRAG" / "docs"
        
        if not docs_path.exists():
            print(f"Warning: Docs directory not found: {docs_path}")
            return ""
        
        documents = []
        for md_file in docs_path.glob("**/*.md"):
            try:
                content = md_file.read_text(encoding="utf-8")
                documents.append(f"# {md_file.name}\n{content}")
            except Exception as e:
                print(f"Warning: Failed to load {md_file}: {e}")
        
        if documents:
            print(f"RAG: Loaded {len(documents)} document(s)")
            return "\n\n---\n\n".join(documents)
        return ""
    
    def set_images(self, image_paths: list):
        """设置当前对话要附加的图片"""
        self.current_images = image_paths or []
        if self.current_images:
            print(f"RAG: {len(self.current_images)} image(s) attached")
    
    def clear_images(self):
        """清除附加的图片"""
        self.current_images = []
    
    def _record_user_input(self) -> str:
        """
        录制用户输入，支持更长时间和静音检测
        当检测到持续静音时提前结束录音
        
        Returns:
            WAV 文件路径，失败返回 None
        """
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
            temp_file = f.name
        
        try:
            cmd = [
                'arecord',
                '-D', self.device_name,
                '-f', 'S16_LE',
                '-r', str(self.sample_rate),
                '-c', str(self.channels),
                '-d', str(int(self.user_record_seconds)),
                temp_file
            ]
            
            print(f"🎤 Recording... (max {self.user_record_seconds}s, speak now)")
            
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            process.wait(timeout=self.user_record_seconds + 2)
            
            if process.returncode != 0:
                if os.path.exists(temp_file):
                    os.unlink(temp_file)
                return None
            
            print("🎤 Recording complete")
            return temp_file
            
        except Exception as e:
            print(f"Error: Recording error: {e}")
            if os.path.exists(temp_file):
                os.unlink(temp_file)
            return None
    
    def _encode_image(self, image_path: str) -> dict:
        """将图片编码为 base64 并返回 API 格式"""
        path = Path(image_path)
        if not path.exists():
            print(f"Warning: Image not found: {image_path}")
            return None
        
        suffix = path.suffix.lower()
        media_types = {
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".gif": "image/gif",
            ".webp": "image/webp",
        }
        media_type = media_types.get(suffix, "image/png")
        
        with open(path, "rb") as f:
            encoded = base64.b64encode(f.read()).decode("utf-8")
        
        return {
            "type": "image_url",
            "image_url": {"url": f"data:{media_type};base64,{encoded}"}
        }
    
    def chat_with_rag(self, user_text: str, image_paths: list = None) -> str:
        """
        RAG 对话：文字 + 图片（可选）+ 知识库 → 文字回答
        
        Args:
            user_text: 用户问题（文字）
            image_paths: 图片路径列表（可选）
        
        Returns:
            GPT 的文字回答
        """
        if not self.client:
            return "Sorry, I'm not connected."
        
        if not user_text or not user_text.strip():
            return "I didn't catch that. Could you repeat?"
        
        # 构建系统提示（使用全局 base_prompt）
        if self.docs_context:
            system_prompt = f"""{self.base_prompt}

Knowledge Base:
{self.docs_context}"""
        else:
            system_prompt = self.base_prompt
        
        # 构建用户消息内容
        user_content = [{"type": "text", "text": user_text}]
        
        # 添加图片（如果有）
        images = image_paths or self.current_images
        for img_path in images:
            img_data = self._encode_image(img_path)
            if img_data:
                user_content.append(img_data)
        
        try:
            response = self.client.chat.completions.create(
                model=self.chat_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content}
                ]
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"Error: Chat error: {e}")
            return "Sorry, I encountered an error."
    
    def audio_chat_with_audio_input(self, audio_data: bytes, voice: str = "alloy") -> tuple:
        """
        方案 A：语音输入 → STT → GPT-4o(RAG) → TTS → 语音输出
        
        Args:
            audio_data: WAV 音频数据
            voice: TTS 声音
        
        Returns:
            (文字回答, 音频数据)
        """
        if not self.client:
            return ("Sorry, I'm not connected.", None)
        
        # Step 1: 保存音频到临时文件并转文字
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(audio_data)
            temp_path = f.name
        
        try:
            user_text = self.transcribe_audio(temp_path)
            if not user_text:
                return ("I didn't catch that. Could you repeat?", None)
            
            print(f"User said: {user_text}")
            # 发送用户说的话到 UI
            self.speech_recognized.emit(user_text)
            
            # Step 2: RAG 对话（含知识库和可选图片）
            response_text = self.chat_with_rag(user_text)
            print(f"DOGU: {response_text}")
            
            # Step 3: TTS 转语音
            audio_path = self.text_to_speech(response_text, voice)
            if not audio_path:
                return (response_text, None)
            
            # 读取音频文件
            with open(audio_path, "rb") as f:
                audio_bytes = f.read()
            
            # 清理临时文件
            os.unlink(audio_path)
            
            return (response_text, audio_bytes)
            
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def _get_ros_commander(self):
        """懒加载 ROS Commander"""
        if self._ros_commander is None and ROS_COMMAND_AVAILABLE:
            self._ros_commander = get_commander()
        return self._ros_commander
    
    def process_user_command(self, user_text: str) -> tuple:
        """
        处理用户命令
        
        Args:
            user_text: 用户说的话
        
        Returns:
            (response_text, is_command)
            is_command: True 表示是机器人命令，False 表示是问答
        """
        if not COMMAND_PARSER_AVAILABLE:
            return (None, False)
        
        command = parse_command(user_text)
        if not command:
            return (None, False)
        
        cmd_type = command.get("type")
        
        if cmd_type == "navigate":
            target = command.get("target")
            print(f"🤖 Command: Navigate to {target}")
            
            # 发送 ROS 命令
            commander = self._get_ros_commander()
            if commander and commander.initialized:
                commander.navigate_to(target)
                response = f"Okay, navigating to point {target}."
            else:
                response = f"I'll go to point {target}, but ROS is not connected."
            
            return (response, True)
        
        elif cmd_type == "move_to_user":
            print("🤖 Command: Move to user")
            
            commander = self._get_ros_commander()
            if commander and commander.initialized:
                commander.move_to_user()
                response = "Okay, I'm coming to you."
            else:
                response = "I'll come to you, but ROS is not connected."
            
            return (response, True)
        
        elif cmd_type == "stop":
            print("🤖 Command: Stop")
            
            commander = self._get_ros_commander()
            if commander and commander.initialized:
                commander.stop()
                response = "Stopping now."
            else:
                response = "Stop command received, but ROS is not connected."
            
            return (response, True)
        
        return (None, False)
    
    def _listen_loop(self):
        """监听循环 - 重写以支持更长的用户输入录音时间"""
        import numpy as np
        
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
                print("   Wake word detection will work, but conversation unavailable")
            
            if not self.oww_model:
                print("Warning: openWakeWord model not loaded")
                return
            
            print("✅ Listening... Say 'iroi' to wake up")
            
            is_awake = False
            
            while self.is_listening:
                if not self.is_listening:
                    break
                
                if self.is_speaking:
                    time.sleep(0.1)
                    continue
                
                # 唤醒词检测：使用短时间录音
                wav_path = self._record_alsa()
                
                if not self.is_listening or wav_path is None:
                    time.sleep(0.1)
                    continue
                
                # 读取音频并检测能量
                audio_data = self._read_wav_file(wav_path)
                energy = self._check_audio_energy(audio_data)
                
                if energy > 300:  # 有声音
                    print(f"🔊 Sound detected! (energy: {energy:.1f}, device: {self.device_name})")
                    print(f"   DEBUG: is_awake={is_awake}, oww_model={self.oww_model is not None}")
                    
                    if not is_awake:
                        # 未唤醒：检测唤醒词
                        audio_np = self._wav_to_numpy(wav_path)
                        print(f"   DEBUG: audio_np length={len(audio_np)}")
                        if len(audio_np) > 0:
                            try:
                                prediction = self.oww_model.predict(audio_np)
                                confidence = prediction.get("eyeroeee", 0.0)
                                
                                # 调试：始终显示置信度
                                print(f"🎯 Wake word confidence: {confidence:.3f} (threshold: {self.oww_threshold})")
                                
                                if confidence > self.oww_threshold:  # 使用阈值
                                    print(f"🔔 Wake word detected! (confidence: {confidence:.3f})")
                                    is_awake = True
                                    
                                    self.wake_word_detected.emit("Hi, iRoi")
                                    self.response_ready.emit(self.wake_response)
                                    
                                    # 播放唤醒回复
                                    self.speak(self.wake_response)
                                    while self.is_speaking and self.is_listening:
                                        time.sleep(0.1)
                            except Exception as e:
                                print(f"Warning: Wake word detection error: {e}")
                    else:
                        # 已唤醒：使用更长时间录制用户输入
                        if os.path.exists(wav_path):
                            os.unlink(wav_path)
                        
                        # 倒计时提示用户准备说话
                        print("\n🎯 Get ready to speak...")
                        self.speech_recognized.emit("🎯 Get ready to speak...")
                        for i in [2, 1]:
                            print(f"   {i}...")
                            time.sleep(1)
                        print("   🎤 NOW! Speak your question!")
                        self.speech_recognized.emit("🎤 Speak your question now!")
                        
                        user_wav = self._record_user_input()
                        if user_wav is None:
                            print("Recording failed, please try again")
                            is_awake = False
                            continue
                        
                        # 读取录音文件
                        with open(user_wav, 'rb') as f:
                            wav_data = f.read()
                        
                        # Step 1: STT - 语音转文字
                        print("🎯 Transcribing...")
                        user_text = self.transcribe_audio(user_wav)
                        
                        if not user_text:
                            print("❌ Could not transcribe audio")
                            self.speech_recognized.emit("Could not understand, please try again.")
                            is_awake = False
                            if os.path.exists(user_wav):
                                os.unlink(user_wav)
                            continue
                        
                        print(f"👤 User said: {user_text}")
                        self.speech_recognized.emit(f"You said: {user_text}")
                        
                        # Step 2: 尝试解析命令
                        cmd_response, is_command = self.process_user_command(user_text)
                        
                        if is_command:
                            # 是机器人命令，直接回复
                            print(f"🤖 DOGU: {cmd_response}")
                            text_response = cmd_response
                            audio_path = self.text_to_speech(text_response, self.tts_voice)
                            if audio_path:
                                with open(audio_path, "rb") as f:
                                    audio_bytes = f.read()
                                os.unlink(audio_path)
                            else:
                                audio_bytes = None
                        else:
                            # 不是命令，进行 RAG 对话
                            print("💬 Processing with RAG...")
                            self.speech_recognized.emit("Processing your question...")
                            text_response = self.chat_with_rag(user_text)
                            print(f"🤖 DOGU: {text_response}")
                            audio_path = self.text_to_speech(text_response, self.tts_voice)
                            if audio_path:
                                with open(audio_path, "rb") as f:
                                    audio_bytes = f.read()
                                os.unlink(audio_path)
                            else:
                                audio_bytes = None
                        
                        if audio_bytes:
                            self.response_ready.emit(text_response)
                            
                            # 保存并播放音频
                            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
                                f.write(audio_bytes)
                                audio_path = f.name
                            
                            self.is_speaking = True
                            self._play_audio(audio_path)
                            os.unlink(audio_path)
                            self.is_speaking = False
                            self.speaking_finished.emit()
                        
                        # 清理并结束
                        if os.path.exists(user_wav):
                            os.unlink(user_wav)
                        
                        print("Conversation complete")
                        self.stop_listening()
                        if self._app_instance:
                            from PyQt6.QtCore import QTimer
                            QTimer.singleShot(100, self._app_instance.quit)
                        break
                
                # 清理临时文件
                if os.path.exists(wav_path):
                    os.unlink(wav_path)
        
        except KeyboardInterrupt:
            print("\nListening interrupted")
        except Exception as e:
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()
        finally:
            self.is_listening = False


# 兼容别名
VoiceAssistant = VoiceAssistantRAG


if __name__ == "__main__":
    import sys
    
    # 检查是否为文字测试模式
    if len(sys.argv) > 1 and sys.argv[1] == "--text":
        print("=" * 50)
        print("RAG Text Test Mode (no voice)")
        print("=" * 50)
        
        assistant = VoiceAssistantRAG()
        
        if assistant.docs_context:
            print(f"\nKnowledge base loaded: {len(assistant.docs_context)} chars")
        else:
            print("\nWarning: No knowledge base loaded!")
        
        print("\nType your question (or 'quit' to exit):")
        while True:
            try:
                question = input("\nQ: ").strip()
                if question.lower() in ('quit', 'exit', 'q'):
                    break
                if not question:
                    continue
                
                print("Processing...")
                response = assistant.chat_with_rag(question)
                print(f"\nA: {response}")
            except (KeyboardInterrupt, EOFError):
                break
        print("\nGoodbye!")
    else:
        # 语音模式
        print("=" * 50)
        print("DOGU Voice Assistant (RAG version - Plan A)")
        print("=" * 50)
        
        from PyQt6.QtWidgets import QApplication
        
        app = QApplication(sys.argv)
        
        assistant = VoiceAssistantRAG()
        assistant.set_app_instance(app)
        
        print("\nStarting to listen, say 'iroi' to wake up...")
        assistant.start_listening()
        
        try:
            sys.exit(app.exec())
        except KeyboardInterrupt:
            print("\nProgram interrupted")
            assistant.stop_listening()
            app.quit()
            os._exit(0)
