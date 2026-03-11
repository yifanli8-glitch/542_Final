"""
默认面板 - 显示眼睛动画和欢迎文字
"""

import os
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PyQt6.QtCore import Qt, QSize, QTimer
from PyQt6.QtGui import QFont, QMovie


class DefaultPanel(QWidget):
    """默认面板 - 眼睛动画 + 欢迎文字 + 对话文字"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(1080, 1920)
        self.setStyleSheet("background-color: #000000;")
        
        # 轮播提示语
        self.hint_messages = [
            'Say "Hi Iroi" to wake me up',
            "I can help you with your lab",
            "I'm your TA robot"
        ]
        self.current_hint_index = 0
        self.current_char_index = 0
        self.typing_timer = None
        self.display_timer = None
        
        self.init_ui()
        
        # 3秒后切换到眼睛模式
        QTimer.singleShot(3000, self.show_eyes)
    
    def init_ui(self):
        """初始化 UI"""
        # 主布局
        main_layout = QVBoxLayout(self)
        main_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.setSpacing(80)
        main_layout.setContentsMargins(50, 50, 50, 50)
        
        # 上方弹性空间
        main_layout.addStretch(1)
        
        # ═══ 对话文字（绝对定位，在顶部）═══
        self.speech_label = QLabel("", self)
        self.speech_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        speech_font = QFont("Silkscreen", 48)
        speech_font.setBold(True)
        self.speech_label.setFont(speech_font)
        self.speech_label.setStyleSheet("color: #C9D9E8;")
        self.speech_label.setFixedSize(1080, 100)
        self.speech_label.move(0, 200)
        self.speech_label.hide()
        
        # ═══ 轮播提示语（在 GIF 上方）═══
        self.hint_label = QLabel("", self)
        self.hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hint_label.setWordWrap(True)  # 自动换行
        hint_font = QFont("Silkscreen", 42)
        self.hint_label.setFont(hint_font)
        self.hint_label.setStyleSheet("color: #7CDAFF;")
        self.hint_label.setFixedSize(1000, 150)  # 增加高度以容纳两行
        self.hint_label.move(40, 320)  # 上方中间位置
        self.hint_label.hide()
        
        # ═══ 欢迎文字 ═══
        self.welcome_label = QLabel("WELCOME\nTO DOGIX")
        self.welcome_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        font = QFont("Silkscreen", 96)
        font.setBold(True)
        self.welcome_label.setFont(font)
        self.welcome_label.setStyleSheet("color: #C9D9E8;")
        main_layout.addWidget(self.welcome_label)
        
        # ═══ 眼睛 GIF ═══
        self.eyes_label = QLabel()
        self.eyes_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # 加载 GIF 动画
        script_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        gif_path = os.path.join(script_dir, "Basic_blink.gif")
        self.eyes_movie = QMovie(gif_path)
        
        # 跳转到第一帧获取原始尺寸
        self.eyes_movie.jumpToFrame(0)
        original_size = self.eyes_movie.currentImage().size()
        
        # 等比例缩小 GIF，确保宽度不超过 980（留边距）
        if original_size.width() > 0:
            max_width = 980
            scale_factor = min(0.6, max_width / original_size.width())
            new_width = int(original_size.width() * scale_factor)
            new_height = int(original_size.height() * scale_factor)
            self.eyes_movie.setScaledSize(QSize(new_width, new_height))
        
        self.eyes_label.setMovie(self.eyes_movie)
        self.eyes_label.hide()
        main_layout.addWidget(self.eyes_label)
        
        # 下方弹性空间
        main_layout.addStretch(1)
    
    def show_eyes(self):
        """显示眼睛，隐藏欢迎文字"""
        self.welcome_label.hide()
        self.eyes_label.show()
        self.eyes_movie.start()
        
        # 开始轮播提示语
        self.hint_label.show()
        self.start_hint_carousel()
    
    def set_speech_text(self, text: str):
        """设置对话文字"""
        if text:
            self.speech_label.setText(text)
            self.speech_label.show()
        else:
            self.speech_label.hide()
    
    def start_animation(self):
        """开始眼睛动画"""
        self.eyes_movie.start()
    
    def stop_animation(self):
        """停止眼睛动画"""
        self.eyes_movie.stop()
    
    # ═══ 轮播提示语功能 ═══
    
    def start_hint_carousel(self):
        """开始轮播提示语"""
        self.current_hint_index = 0
        self.start_typing_effect()
    
    def start_typing_effect(self):
        """开始打字机效果"""
        self.current_char_index = 0
        self.hint_label.setText("")
        
        # 停止之前的定时器
        if self.typing_timer:
            self.typing_timer.stop()
        if self.display_timer:
            self.display_timer.stop()
        
        # 打字机效果定时器（每50ms显示一个字符）
        self.typing_timer = QTimer()
        self.typing_timer.timeout.connect(self.type_next_char)
        self.typing_timer.start(50)
    
    def type_next_char(self):
        """显示下一个字符"""
        current_message = self.hint_messages[self.current_hint_index]
        
        if self.current_char_index < len(current_message):
            # 显示到当前字符
            self.hint_label.setText(current_message[:self.current_char_index + 1])
            self.current_char_index += 1
        else:
            # 打字完成，停止打字定时器
            self.typing_timer.stop()
            
            # 停留3秒后切换到下一句
            self.display_timer = QTimer()
            self.display_timer.setSingleShot(True)
            self.display_timer.timeout.connect(self.next_hint_message)
            self.display_timer.start(3000)
    
    def next_hint_message(self):
        """切换到下一条提示语"""
        self.current_hint_index = (self.current_hint_index + 1) % len(self.hint_messages)
        self.start_typing_effect()
    
    def stop_hint_carousel(self):
        """停止轮播"""
        if self.typing_timer:
            self.typing_timer.stop()
        if self.display_timer:
            self.display_timer.stop()
        self.hint_label.hide()