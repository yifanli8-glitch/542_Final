#!/usr/bin/env python3
"""
DOGU 带语音功能的启动脚本

使用方法:
    python3 scripts/start_with_voice.py

功能:
    - 说 "Hi DOGU" 唤醒机器人
    - 界面显示对话文字（不显示眼睛动画）
    - 机器人语音回复
"""

import sys
import os

# 添加父目录到 Python 路径，以便导入项目模块
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer
from robot_ui import RobotUI, RobotMode
from voice_assistant import VoiceAssistant


class DOGUWithVoice:
    """带语音功能的DOGU"""
    
    def __init__(self):
        # 创建UI
        self.window = RobotUI()
        
        # 创建语音助手
        self.voice = VoiceAssistant()
        
        # 设置唤醒词
        self.voice.set_wake_words(["hi dogu", "hey dogu", "hello dogu", "hi dog you"])
        self.voice.set_wake_response("Hi! How can I help you today!")
        
        # 状态
        self.is_awake = False
        self.conversation_timeout = None
        
        # 连接信号
        self.voice.speech_recognized.connect(self.on_speech_recognized)
        self.voice.wake_word_detected.connect(self.on_wake_word)
        self.voice.speaking_started.connect(self.on_speaking_started)
        self.voice.speaking_finished.connect(self.on_speaking_finished)
        self.voice.response_ready.connect(self.on_response_ready)
        self.voice.error_occurred.connect(self.on_error)
    
    def on_wake_word(self):
        """检测到唤醒词 - 切换到对话模式"""
        print("🔔 唤醒词检测到!")
        self.is_awake = True
        
        # 切换到对话模式，显示文字
        self.window.set_mode_conversation()
        self.window.set_user_text("Hi DOGU!")
        self.window.set_robot_text("Hi! How can I help you today!")
        self.window.set_conversation_status("🎤 Listening...")
        
        # 设置对话超时
        self.reset_conversation_timeout()
    
    def on_speech_recognized(self, text: str):
        """识别到语音 - 显示用户说的话"""
        print(f"📝 识别: {text}")
        
        text_lower = text.lower().replace(",", "").replace(".", "").replace("!", "")
        
        # 如果已唤醒，显示用户说的话
        if self.is_awake:
            is_wake_word = any(w in text_lower for w in self.voice.wake_words)
            if not is_wake_word and len(text) > 3:
                print(f"❓ 用户问题: {text}")
                
                # 显示用户的问题
                self.window.set_user_text(text)
                self.window.set_robot_text("...")
                self.window.set_conversation_status("🤔 Thinking...")
                
                # 用 GPT 回答
                self.voice.audio_chat_and_play(text)
                
                # 重置超时
                self.reset_conversation_timeout()
    
    def on_response_ready(self, response: str):
        """机器人回复准备好 - 显示回复文字"""
        print(f"🤖 回答: {response}")
        
        # 在界面上显示机器人的回复
        self.window.set_robot_text(response)
        self.window.set_conversation_status("🔊 Speaking...")
    
    def on_speaking_started(self):
        """开始说话"""
        print("🔊 机器人说话中...")
        self.window.set_conversation_status("🔊 Speaking...")
    
    def on_speaking_finished(self):
        """说话结束"""
        print("🔊 说话结束")
        
        if self.is_awake:
            self.window.set_conversation_status("🎤 Listening...")
    
    def on_error(self, error: str):
        """发生错误"""
        print(f"❌ 错误: {error}")
        self.window.set_conversation_status(f"❌ Error: {error[:30]}")
    
    def reset_conversation_timeout(self):
        """重置对话超时"""
        if self.conversation_timeout:
            self.conversation_timeout.stop()
        
        self.conversation_timeout = QTimer()
        self.conversation_timeout.setSingleShot(True)
        self.conversation_timeout.timeout.connect(self.sleep)
        self.conversation_timeout.start(30000)  # 30秒
    
    def sleep(self):
        """进入休眠状态"""
        print("😴 对话超时，进入休眠...")
        self.is_awake = False
        self.window.set_mode_default()  # 切回眼睛动画
    
    def start(self):
        """启动"""
        self.window.show()
        
        # 延迟启动语音监听
        QTimer.singleShot(4000, self.start_voice)
    
    def start_voice(self):
        """启动语音监听"""
        print("\n" + "=" * 50)
        print("🎤 语音助手已启动")
        print("=" * 50)
        print("\n说 'Hi DOGU' 唤醒机器人")
        print("唤醒后界面会显示对话文字")
        print("30秒无对话自动休眠\n")
        
        # 使用纯音频模式
        self.voice.start_listening(audio_mode=True)


def main():
    # 尝试从 config.py 读取 API Key
    try:
        from config import OPENAI_API_KEY
        if OPENAI_API_KEY and OPENAI_API_KEY != "在这里填入你的API Key":
            os.environ["OPENAI_API_KEY"] = OPENAI_API_KEY
            print(f"✅ API Key 已从 config.py 读取: {OPENAI_API_KEY[:8]}...")
    except ImportError:
        pass
    
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("=" * 50)
        print("⚠️  请在 config.py 中设置 OPENAI_API_KEY")
        print("=" * 50)
    
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    dogu = DOGUWithVoice()
    dogu.start()
    
    print("\n🎮 控制键:")
    print("   1 - 默认模式（眼睛）")
    print("   2 - I AM COMING")
    print("   3 - I AM LISTENING")
    print("   4 - FOLLOW ME")
    print("   5 - 系统状态")
    print("   6 - 地图")
    print("   7 - 摄像头")
    print("   8 - 对话模式")
    print("   F/F11 - 全屏")
    print("   ESC - 退出\n")
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
