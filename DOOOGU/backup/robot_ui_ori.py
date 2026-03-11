#!/usr/bin/env python3
"""
DOGU - 机器人交互主界面 (GUI版本)
自适应屏幕大小，内容等比例缩放

模式：
- 默认眼睛（只显示眼睛）
- I AM COMING（招手检测）
- I AM LISTENING（语音监听）
- FOLLOW ME（跟随模式）
- 系统状态（检测界面）
"""

import sys
import os
import argparse
from datetime import datetime
from enum import Enum
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, 
    QVBoxLayout, QHBoxLayout, QGraphicsView, QGraphicsScene,
    QGraphicsProxyWidget, QFrame, QPushButton, QScrollArea,
    QGridLayout, QSizePolicy
)
from PyQt6.QtCore import Qt, QTimer, QRectF, QSize, QThread, pyqtSignal
from PyQt6.QtGui import QFont, QMovie, QPixmap, QImage, QPainter, QColor, QPen
import random
import urllib.request
import threading
import cv2


# 获取脚本所在目录
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


class RobotMode(Enum):
    """机器人模式"""
    DEFAULT = "default"           # 默认眼睛
    COMING = "coming"             # I AM COMING
    LISTENING = "listening"       # I AM LISTENING
    FOLLOW = "follow"             # FOLLOW ME
    STATUS = "status"             # 系统状态
    MAP = "map"                   # 地图
    CAMERA = "camera"             # 摄像头
    CONVERSATION = "conversation" # 对话模式（显示文字）
    LAB_SELECT = "lab_select"     # 实验室选择
    LAB_DETAIL = "lab_detail"     # 实验室详情
    QA_CHAT = "qa_chat"           # 问答对话


class StatusItem(QFrame):
    """状态项组件"""
    
    def __init__(self, icon: str, label: str, value: str = "---", parent=None):
        super().__init__(parent)
        self.setStyleSheet("""
            QFrame {
                background-color: #1a1a2e;
                border: 2px solid #7CDAFF;
                border-radius: 20px;
            }
        """)
        self.setFixedHeight(120)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(30, 20, 30, 20)
        layout.setSpacing(20)
        
        # 图标
        icon_label = QLabel(icon)
        icon_font = QFont("Noto Color Emoji", 40)
        icon_label.setFont(icon_font)
        icon_label.setStyleSheet("border: none;")
        icon_label.setFixedWidth(80)
        layout.addWidget(icon_label)
        
        # 标签和值容器
        text_layout = QVBoxLayout()
        text_layout.setSpacing(5)
        
        # 标签
        label_widget = QLabel(label)
        label_font = QFont("Silkscreen", 18)
        label_widget.setFont(label_font)
        label_widget.setStyleSheet("color: #888888; border: none;")
        text_layout.addWidget(label_widget)
        
        # 值
        self.value_label = QLabel(value)
        value_font = QFont("Silkscreen", 28)
        value_font.setBold(True)
        self.value_label.setFont(value_font)
        self.value_label.setStyleSheet("color: #7CDAFF; border: none;")
        text_layout.addWidget(self.value_label)
        
        layout.addLayout(text_layout)
        layout.addStretch()
    
    def set_value(self, value: str, color: str = "#7CDAFF"):
        """设置值"""
        self.value_label.setText(value)
        self.value_label.setStyleSheet(f"color: {color}; border: none;")


class StatusPanel(QWidget):
    """系统状态面板"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(1080, 1920)
        self.setStyleSheet("background-color: #000000;")
        
        # 状态数据（模拟）
        self.battery_level = 85
        self.mic_status = True
        self.video_status = True
        self.wave_detected = False
        
        self.init_ui()
        self.start_timer()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(50, 80, 50, 80)
        layout.setSpacing(30)
        
        # 标题
        title = QLabel("SYSTEM STATUS")
        title_font = QFont("Silkscreen", 48)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setStyleSheet("color: #7CDAFF;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        layout.addSpacing(50)
        
        # 时间
        self.time_item = StatusItem("🕐", "TIME", "00:00:00")
        layout.addWidget(self.time_item)
        
        # 日期
        self.date_item = StatusItem("📅", "DATE", "2024-01-01")
        layout.addWidget(self.date_item)
        
        # 电池
        self.battery_item = StatusItem("🔋", "BATTERY", "85%")
        layout.addWidget(self.battery_item)
        
        # 麦克风
        self.mic_item = StatusItem("🎤", "MICROPHONE", "READY")
        layout.addWidget(self.mic_item)
        
        # 摄像头
        self.video_item = StatusItem("📷", "CAMERA", "READY")
        layout.addWidget(self.video_item)
        
        # 招手检测
        self.wave_item = StatusItem("👋", "WAVE DETECT", "NO")
        layout.addWidget(self.wave_item)
        
        layout.addStretch()
        
        # 底部提示
        hint = QLabel("Press 1-4 to switch mode")
        hint_font = QFont("Silkscreen", 20)
        hint.setFont(hint_font)
        hint.setStyleSheet("color: #555555;")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(hint)
    
    def start_timer(self):
        """启动定时器更新时间"""
        self.update_timer = QTimer(self)
        self.update_timer.timeout.connect(self.update_status)
        self.update_timer.start(1000)
        self.update_status()
    
    def update_status(self):
        """更新状态显示"""
        now = datetime.now()
        self.time_item.set_value(now.strftime("%H:%M:%S"))
        self.date_item.set_value(now.strftime("%Y-%m-%d"))
        
        # 电池颜色
        battery_color = "#4ade80" if self.battery_level > 50 else "#fbbf24" if self.battery_level > 20 else "#ef4444"
        self.battery_item.set_value(f"{self.battery_level}%", battery_color)
        
        # 麦克风状态
        mic_text = "READY" if self.mic_status else "OFF"
        mic_color = "#4ade80" if self.mic_status else "#ef4444"
        self.mic_item.set_value(mic_text, mic_color)
        
        # 摄像头状态
        video_text = "READY" if self.video_status else "OFF"
        video_color = "#4ade80" if self.video_status else "#ef4444"
        self.video_item.set_value(video_text, video_color)
        
        # 招手检测
        wave_text = "YES!" if self.wave_detected else "NO"
        wave_color = "#4ade80" if self.wave_detected else "#888888"
        self.wave_item.set_value(wave_text, wave_color)
    
    def set_battery(self, level: int):
        """设置电池电量"""
        self.battery_level = level
    
    def set_mic_status(self, status: bool):
        """设置麦克风状态"""
        self.mic_status = status
    
    def set_video_status(self, status: bool):
        """设置摄像头状态"""
        self.video_status = status
    
    def set_wave_detected(self, detected: bool):
        """设置招手检测状态"""
        self.wave_detected = detected


class LabButton(QPushButton):
    """实验室按钮组件"""
    
    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setFixedSize(275, 100)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFont(QFont("Silkscreen", 32))
        self.setStyleSheet("""
            QPushButton {
                background-color: rgba(124, 218, 255, 0.8);
                color: #FFFFFF;
                border: none;
                border-radius: 50px;
                font-weight: bold;
                padding: 0px;
                text-align: center;
            }
            QPushButton:hover {
                background-color: rgba(124, 218, 255, 0.95);
            }
            QPushButton:pressed {
                background-color: rgba(100, 180, 220, 0.9);
            }
            QPushButton:focus {
                outline: none;
                border: none;
            }
        """)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)


class BackButton(QPushButton):
    """返回按钮"""
    
    def __init__(self, parent=None):
        super().__init__("◀", parent)
        self.setFixedSize(60, 60)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFont(QFont("Silkscreen", 20))
        self.setStyleSheet("""
            QPushButton {
                background-color: rgba(124, 218, 255, 0.8);
                color: #FFFFFF;
                border: none;
                border-radius: 30px;
                font-weight: bold;
                padding: 0px;
            }
            QPushButton:hover {
                background-color: rgba(124, 218, 255, 0.95);
            }
            QPushButton:pressed {
                background-color: rgba(100, 180, 220, 0.9);
            }
            QPushButton:focus {
                outline: none;
                border: none;
            }
        """)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)


class LabSelectPanel(QWidget):
    """实验室选择面板"""
    
    lab_selected = pyqtSignal(int)  # 选择的实验室编号
    back_clicked = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(1080, 1920)
        self.setStyleSheet("background-color: #000011;")
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(50, 50, 50, 50)
        layout.setSpacing(30)
        
        # 返回按钮
        back_btn = BackButton()
        back_btn.clicked.connect(self.back_clicked.emit)
        layout.addWidget(back_btn, alignment=Qt.AlignmentFlag.AlignLeft)
        
        layout.addSpacing(30)
        
        # 标题
        title = QLabel("PLEASE SELECT\nA LAB SECTION")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_font = QFont("Silkscreen", 48)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setStyleSheet("color: #C9D9E8;")
        layout.addWidget(title)
        
        layout.addSpacing(80)
        
        # 分类标题
        section_title = QLabel("SENSOR AND CIRCUIT")
        section_title.setFont(QFont("Silkscreen", 32))
        section_title.setStyleSheet("color: #C9D9E8;")
        section_title.setContentsMargins(65, 0, 0, 0)  # 左边距对齐按钮
        layout.addWidget(section_title, alignment=Qt.AlignmentFlag.AlignLeft)
        
        layout.addSpacing(30)
        
        # LAB 按钮网格
        grid_container = QWidget()
        grid_layout = QGridLayout(grid_container)
        grid_layout.setSpacing(50)
        grid_layout.setContentsMargins(0, 0, 0, 0)
        
        for i in range(8):
            btn = LabButton(f"LAB {i + 1}")
            btn.clicked.connect(lambda checked, lab=i+1: self.lab_selected.emit(lab))
            row = i // 3
            col = i % 3
            grid_layout.addWidget(btn, row, col, alignment=Qt.AlignmentFlag.AlignCenter)
        
        layout.addWidget(grid_container, alignment=Qt.AlignmentFlag.AlignCenter)
        
        layout.addStretch()


class LabDetailPanel(QWidget):
    """实验室详情面板"""
    
    question_selected = pyqtSignal(str, str, int)  # (lab_name, section_name, question_num)
    back_clicked = pyqtSignal()
    lecture_review_clicked = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(1080, 1920)
        self.setStyleSheet("background-color: #000011;")
        self.current_lab = 1
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(50, 50, 50, 50)
        layout.setSpacing(20)
        
        # 顶部栏
        top_bar = QHBoxLayout()
        
        # 返回按钮
        back_btn = BackButton()
        back_btn.clicked.connect(self.back_clicked.emit)
        top_bar.addWidget(back_btn)
        
        # LAB 标签
        self.lab_label = QLabel("LAB 1")
        self.lab_label.setFont(QFont("Silkscreen", 14))
        self.lab_label.setStyleSheet("color: #888888;")
        top_bar.addWidget(self.lab_label)
        top_bar.addStretch()
        
        layout.addLayout(top_bar)
        
        layout.addSpacing(30)
        
        # 标题
        self.title_label = QLabel("LAB 1")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_font = QFont("Silkscreen", 48)
        title_font.setBold(True)
        self.title_label.setFont(title_font)
        self.title_label.setStyleSheet("color: #7CDAFF;")
        layout.addWidget(self.title_label)
        
        layout.addSpacing(40)
        
        # LECTURE REVIEW 按钮
        lecture_btn = QPushButton("LECTURE REVIEW")
        lecture_btn.setFixedSize(380, 70)
        lecture_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        lecture_btn.setFont(QFont("Silkscreen", 24))
        lecture_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(124, 218, 255, 0.8);
                color: #FFFFFF;
                border: none;
                border-radius: 35px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: rgba(124, 218, 255, 1.0);
            }
        """)
        lecture_btn.clicked.connect(self.lecture_review_clicked.emit)
        layout.addWidget(lecture_btn, alignment=Qt.AlignmentFlag.AlignCenter)
        
        layout.addSpacing(50)
        
        # Section 1: POWER SUPPLY & MULTIMETER
        self._add_section(layout, "🔋", "POWER SUPPLY & MULTIMETER", 4, "power_supply")
        
        layout.addSpacing(30)
        
        # Section 2: OSCILLOSCOPE & SIGNAL GENERATOR
        self._add_section(layout, "📟", "OSCILLOSCOPE &\nSIGNAL GENERATOR", 3, "oscilloscope")
        
        layout.addStretch()
    
    def _add_section(self, parent_layout, icon: str, title: str, num_questions: int, section_id: str):
        """添加一个问题分区"""
        # 标题行
        title_layout = QHBoxLayout()
        
        icon_label = QLabel(icon)
        icon_label.setFont(QFont("Noto Color Emoji", 20))
        icon_label.setStyleSheet("color: #4ade80;")
        title_layout.addWidget(icon_label)
        
        title_label = QLabel(title)
        title_label.setFont(QFont("Silkscreen", 20))
        title_label.setStyleSheet("color: #FFFFFF;")
        title_layout.addWidget(title_label)
        title_layout.addStretch()
        
        parent_layout.addLayout(title_layout)
        parent_layout.addSpacing(20)
        
        # 问题按钮
        btn_container = QWidget()
        btn_layout = QGridLayout(btn_container)
        btn_layout.setSpacing(50)
        btn_layout.setContentsMargins(0, 0, 0, 0)
        
        for i in range(num_questions):
            btn = LabButton(f"Q {i + 1}")
            btn.clicked.connect(
                lambda checked, q=i+1, s=section_id: 
                self.question_selected.emit(f"LAB {self.current_lab}", s, q)
            )
            row = i // 3
            col = i % 3
            btn_layout.addWidget(btn, row, col, alignment=Qt.AlignmentFlag.AlignLeft)
        
        parent_layout.addWidget(btn_container)
    
    def set_lab(self, lab_num: int):
        """设置当前实验室"""
        self.current_lab = lab_num
        self.lab_label.setText(f"LAB {lab_num}")
        self.title_label.setText(f"LAB {lab_num}")


class QAChatPanel(QWidget):
    """问答对话面板"""
    
    back_clicked = pyqtSignal()
    message_sent = pyqtSignal(str)  # 用户发送的消息
    chat_clicked = pyqtSignal()     # 点击聊天区域
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(1080, 1920)
        self.setStyleSheet("background-color: #000011;")
        self.current_path = ""
        self.question_text = ""
        self.question_num = 1
        self.conversation_stage = 0  # 对话阶段
        self.messages = []  # [(is_user, text, has_image), ...]
        self.init_ui()
    
    def mousePressEvent(self, event):
        """点击时推进对话"""
        super().mousePressEvent(event)
        self.advance_conversation()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(50, 40, 50, 50)
        layout.setSpacing(15)
        
        # 路径标签（顶部）
        self.path_label = QLabel("LAB 1/POWER SUPPLY AND MULTIMETER/Q1")
        self.path_label.setFont(QFont("Silkscreen", 14))
        self.path_label.setStyleSheet("color: #888888;")
        layout.addWidget(self.path_label)
        
        # 返回按钮
        back_btn = BackButton()
        back_btn.clicked.connect(self.back_clicked.emit)
        layout.addWidget(back_btn, alignment=Qt.AlignmentFlag.AlignLeft)
        
        layout.addSpacing(20)
        
        # 问题框
        question_frame = QWidget()
        question_layout = QHBoxLayout(question_frame)
        question_layout.setContentsMargins(0, 0, 0, 0)
        question_layout.setSpacing(20)
        
        # Q 标签
        self.q_label = QLabel("Q 1")
        self.q_label.setFont(QFont("Silkscreen", 24))
        self.q_label.setStyleSheet("color: #7CDAFF;")
        self.q_label.setFixedWidth(70)
        question_layout.addWidget(self.q_label, alignment=Qt.AlignmentFlag.AlignTop)
        
        # 问题文字（支持富文本下划线）
        self.question_label = QLabel()
        self.question_label.setFont(QFont("Silkscreen", 18))
        self.question_label.setStyleSheet("color: #FFFFFF;")
        self.question_label.setWordWrap(True)
        self.question_label.setTextFormat(Qt.TextFormat.RichText)
        question_layout.addWidget(self.question_label, stretch=1)
        
        layout.addWidget(question_frame)
        
        layout.addSpacing(30)
        
        # 对话区域（滚动）
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet("""
            QScrollArea {
                background-color: transparent;
                border: none;
            }
            QScrollBar:vertical {
                background-color: #1a1a2e;
                width: 10px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background-color: #7CDAFF;
                border-radius: 5px;
                min-height: 30px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)
        
        self.chat_container = QWidget()
        self.chat_layout = QVBoxLayout(self.chat_container)
        self.chat_layout.setSpacing(25)
        self.chat_layout.setContentsMargins(0, 0, 20, 0)
        self.chat_layout.addStretch()
        
        scroll_area.setWidget(self.chat_container)
        layout.addWidget(scroll_area, stretch=1)
    
    def set_question(self, path: str, question_num: int, question_text: str):
        """设置问题内容"""
        self.current_path = path
        self.question_num = question_num
        self.path_label.setText(path)
        self.q_label.setText(f"Q {question_num}")
        
        # 设置问题文字（带下划线的关键词）
        formatted_text = question_text.replace(
            "READ DC VOLTAGE WITH A MULTIMETER", 
            "<u>READ DC VOLTAGE WITH A MULTIMETER</u>"
        )
        self.question_label.setText(formatted_text)
        self.clear_chat()
    
    def add_message(self, text: str, is_user: bool = False, has_image: bool = False):
        """添加一条消息"""
        msg_widget = QWidget()
        msg_layout = QHBoxLayout(msg_widget)
        msg_layout.setContentsMargins(0, 0, 0, 0)
        msg_layout.setSpacing(15)
        
        if is_user:
            # 用户消息（右侧）
            msg_layout.addStretch()
            
            text_label = QLabel(text)
            text_label.setFont(QFont("Silkscreen", 18))
            text_label.setStyleSheet("color: #FFFFFF;")
            text_label.setWordWrap(True)
            text_label.setMaximumWidth(700)
            text_label.setAlignment(Qt.AlignmentFlag.AlignRight)
            msg_layout.addWidget(text_label)
            
            avatar = QLabel("👤")
            avatar.setFont(QFont("Noto Color Emoji", 28))
            avatar.setFixedWidth(60)
            avatar.setAlignment(Qt.AlignmentFlag.AlignTop)
            msg_layout.addWidget(avatar)
        else:
            # 机器人消息（左侧）
            avatar = QLabel("🎧")
            avatar.setFont(QFont("Noto Color Emoji", 28))
            avatar.setStyleSheet("color: #7CDAFF;")
            avatar.setFixedWidth(60)
            msg_layout.addWidget(avatar, alignment=Qt.AlignmentFlag.AlignTop)
            
            # 消息内容容器（支持文字+图片）
            content_widget = QWidget()
            content_layout = QVBoxLayout(content_widget)
            content_layout.setContentsMargins(0, 0, 0, 0)
            content_layout.setSpacing(15)
            
            text_label = QLabel(text)
            text_label.setFont(QFont("Silkscreen", 18))
            text_label.setStyleSheet("color: #FFFFFF;")
            text_label.setWordWrap(True)
            text_label.setMaximumWidth(800)
            content_layout.addWidget(text_label)
            
            # 如果有图片占位符
            if has_image:
                image_placeholder = QFrame()
                image_placeholder.setFixedSize(600, 300)
                image_placeholder.setStyleSheet("""
                    QFrame {
                        background-color: #CCCCCC;
                        border-radius: 10px;
                    }
                """)
                content_layout.addWidget(image_placeholder)
            
            msg_layout.addWidget(content_widget)
            msg_layout.addStretch()
        
        # 插入到 stretch 之前
        self.chat_layout.insertWidget(self.chat_layout.count() - 1, msg_widget)
        self.messages.append((is_user, text, has_image))
    
    def clear_chat(self):
        """清空对话"""
        self.messages.clear()
        self.conversation_stage = 0
        # 移除所有消息 widget
        while self.chat_layout.count() > 1:
            item = self.chat_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
    
    def advance_conversation(self):
        """推进对话到下一阶段"""
        if self.conversation_stage == 0:
            # 阶段1: 用户回复
            self.add_message("YES, I THINK I DRAW A WRONG ONE.", is_user=True)
            self.conversation_stage = 1
        elif self.conversation_stage == 1:
            # 阶段2: 机器人请求看图
            self.add_message("CAN YOU SHOW YOUR DIAGRAM TO ME?", is_user=False)
            self.conversation_stage = 2
        elif self.conversation_stage == 2:
            # 阶段3: 显示图片
            self.add_message(">>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>", is_user=False, has_image=True)
            self.conversation_stage = 3
        elif self.conversation_stage == 3:
            # 阶段4: 机器人询问
            self.add_message("DO YOU HAVE ANY MORE QUESTIONS?", is_user=False)
            self.conversation_stage = 4
        elif self.conversation_stage == 4:
            # 阶段5: 用户结束
            self.add_message("NO, THANKS", is_user=True)
            self.conversation_stage = 5
        # 阶段5之后不再推进


class MJPEGStreamThread(QThread):
    """MJPEG流获取线程"""
    frame_received = pyqtSignal(bytes)
    connection_status = pyqtSignal(str)
    
    def __init__(self, stream_url):
        super().__init__()
        self.stream_url = stream_url
        self.running = True
    
    def run(self):
        """连接并读取MJPEG流"""
        while self.running:
            try:
                self.connection_status.emit("connecting")
                stream = urllib.request.urlopen(self.stream_url, timeout=5)
                self.connection_status.emit("connected")
                
                buffer = b''
                while self.running:
                    chunk = stream.read(4096)
                    if not chunk:
                        break
                    buffer += chunk
                    
                    # 查找JPEG帧边界
                    start = buffer.find(b'\xff\xd8')  # JPEG开始
                    end = buffer.find(b'\xff\xd9')    # JPEG结束
                    
                    if start != -1 and end != -1 and end > start:
                        jpg_data = buffer[start:end + 2]
                        buffer = buffer[end + 2:]
                        self.frame_received.emit(jpg_data)
                        
            except Exception as e:
                self.connection_status.emit(f"error: {str(e)[:30]}")
                if self.running:
                    import time
                    time.sleep(2)  # 重连等待
    
    def stop(self):
        self.running = False


class LocalCameraThread(QThread):
    """本地摄像头捕获线程"""
    frame_received = pyqtSignal(object)  # numpy array
    connection_status = pyqtSignal(str)
    
    def __init__(self, device_index=0):
        super().__init__()
        self.device_index = device_index
        self.running = True
        self.cap = None
    
    def run(self):
        """打开并读取本地摄像头"""
        self.connection_status.emit("connecting")
        
        # 尝试打开摄像头
        self.cap = cv2.VideoCapture(self.device_index)
        
        if not self.cap.isOpened():
            self.connection_status.emit(f"error: 无法打开摄像头 {self.device_index}")
            return
        
        # 设置分辨率
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        
        self.connection_status.emit("connected")
        
        while self.running:
            ret, frame = self.cap.read()
            if ret:
                # 转换BGR到RGB
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                self.frame_received.emit(frame_rgb)
            else:
                self.connection_status.emit("error: 读取帧失败")
                break
            
            # 控制帧率
            import time
            time.sleep(0.033)  # ~30 FPS
        
        if self.cap:
            self.cap.release()
    
    def stop(self):
        self.running = False
        if self.cap:
            self.cap.release()


class CameraPanel(QWidget):
    """摄像头面板 - 支持本地摄像头、远程流和模拟模式"""
    
    def __init__(self, parent=None, stream_url=None, local_camera_index=0, use_local_camera=True):
        super().__init__(parent)
        self.setFixedSize(1080, 1920)
        self.setStyleSheet("background-color: #000000;")
        
        # 摄像头参数
        self.camera_width = 640
        self.camera_height = 480
        self.fps = 30
        self.frame_count = 0
        self.is_recording = False
        
        # 本地摄像头参数
        self.local_camera_index = local_camera_index
        self.use_local_camera = use_local_camera
        self.local_camera_thread = None
        self.current_frame = None  # numpy array for local camera
        
        # 远程流参数
        self.stream_url = stream_url
        self.stream_thread = None
        self.is_connected = False
        self.current_frame_data = None
        
        self.init_ui()
        
        if self.stream_url:
            self.start_stream()
        elif self.use_local_camera:
            self.start_local_camera()
        else:
            self.start_camera_simulation()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(50, 60, 50, 60)
        layout.setSpacing(20)
        
        # 标题
        title = QLabel("📷 CAMERA VIEW")
        title_font = QFont("Silkscreen", 42)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setStyleSheet("color: #7CDAFF;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        layout.addSpacing(20)
        
        # 摄像头画面容器
        camera_frame = QFrame()
        camera_frame.setStyleSheet("""
            QFrame {
                background-color: #1a1a2e;
                border: 3px solid #7CDAFF;
                border-radius: 15px;
            }
        """)
        camera_frame.setFixedSize(980, 740)
        camera_layout = QVBoxLayout(camera_frame)
        camera_layout.setContentsMargins(10, 10, 10, 10)
        
        # 模拟摄像头画面
        self.camera_display = QLabel()
        self.camera_display.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.camera_display.setFixedSize(960, 720)
        self.camera_display.setStyleSheet("""
            QLabel {
                background-color: #0d0d1a;
                border: none;
                border-radius: 10px;
            }
        """)
        camera_layout.addWidget(self.camera_display)
        layout.addWidget(camera_frame, alignment=Qt.AlignmentFlag.AlignCenter)
        
        layout.addSpacing(20)
        
        # 摄像头信息面板
        info_frame = QFrame()
        info_frame.setStyleSheet("""
            QFrame {
                background-color: #1a1a2e;
                border: 2px solid #4ade80;
                border-radius: 15px;
            }
        """)
        info_layout = QVBoxLayout(info_frame)
        info_layout.setContentsMargins(30, 20, 30, 20)
        info_layout.setSpacing(15)
        
        # 信息标题
        info_title = QLabel("CAMERA INFO")
        info_title_font = QFont("Silkscreen", 24)
        info_title_font.setBold(True)
        info_title.setFont(info_title_font)
        info_title.setStyleSheet("color: #4ade80; border: none;")
        info_layout.addWidget(info_title)
        
        # 分辨率
        res_layout = QHBoxLayout()
        res_icon = QLabel("📐")
        res_icon.setFont(QFont("Noto Color Emoji", 24))
        res_icon.setStyleSheet("border: none;")
        res_layout.addWidget(res_icon)
        res_label = QLabel("Resolution:")
        res_label.setFont(QFont("Silkscreen", 18))
        res_label.setStyleSheet("color: #888888; border: none;")
        res_layout.addWidget(res_label)
        self.res_value = QLabel(f"{self.camera_width} x {self.camera_height}")
        self.res_value.setFont(QFont("Silkscreen", 18))
        self.res_value.setStyleSheet("color: #7CDAFF; border: none;")
        res_layout.addWidget(self.res_value)
        res_layout.addStretch()
        info_layout.addLayout(res_layout)
        
        # FPS
        fps_layout = QHBoxLayout()
        fps_icon = QLabel("⏱️")
        fps_icon.setFont(QFont("Noto Color Emoji", 24))
        fps_icon.setStyleSheet("border: none;")
        fps_layout.addWidget(fps_icon)
        fps_label = QLabel("FPS:")
        fps_label.setFont(QFont("Silkscreen", 18))
        fps_label.setStyleSheet("color: #888888; border: none;")
        fps_layout.addWidget(fps_label)
        self.fps_value = QLabel(f"{self.fps}")
        self.fps_value.setFont(QFont("Silkscreen", 18))
        self.fps_value.setStyleSheet("color: #4ade80; border: none;")
        fps_layout.addWidget(self.fps_value)
        fps_layout.addStretch()
        info_layout.addLayout(fps_layout)
        
        # 帧计数
        frame_layout = QHBoxLayout()
        frame_icon = QLabel("🎞️")
        frame_icon.setFont(QFont("Noto Color Emoji", 24))
        frame_icon.setStyleSheet("border: none;")
        frame_layout.addWidget(frame_icon)
        frame_label = QLabel("Frame:")
        frame_label.setFont(QFont("Silkscreen", 18))
        frame_label.setStyleSheet("color: #888888; border: none;")
        frame_layout.addWidget(frame_label)
        self.frame_value = QLabel("0")
        self.frame_value.setFont(QFont("Silkscreen", 18))
        self.frame_value.setStyleSheet("color: #fbbf24; border: none;")
        frame_layout.addWidget(self.frame_value)
        frame_layout.addStretch()
        info_layout.addLayout(frame_layout)
        
        # 状态
        status_layout = QHBoxLayout()
        status_icon = QLabel("🔴")
        status_icon.setFont(QFont("Noto Color Emoji", 24))
        status_icon.setStyleSheet("border: none;")
        self.status_icon = status_icon
        status_layout.addWidget(status_icon)
        status_label = QLabel("Status:")
        status_label.setFont(QFont("Silkscreen", 18))
        status_label.setStyleSheet("color: #888888; border: none;")
        status_layout.addWidget(status_label)
        self.status_value = QLabel("SIMULATED")
        self.status_value.setFont(QFont("Silkscreen", 18))
        self.status_value.setStyleSheet("color: #fbbf24; border: none;")
        status_layout.addWidget(self.status_value)
        status_layout.addStretch()
        info_layout.addLayout(status_layout)
        
        layout.addWidget(info_frame)
        
        layout.addStretch()
        
        # 底部提示
        self.hint_label = QLabel("Press 1-6 to switch mode | Simulated Camera")
        hint_font = QFont("Silkscreen", 18)
        self.hint_label.setFont(hint_font)
        self.hint_label.setStyleSheet("color: #555555;")
        self.hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.hint_label)
    
    def start_stream(self):
        """启动远程流连接"""
        self.status_value.setText("CONNECTING...")
        self.status_value.setStyleSheet("color: #fbbf24; border: none;")
        self.hint_label.setText(f"Connecting to: {self.stream_url}")
        
        # 启动流获取线程
        self.stream_thread = MJPEGStreamThread(self.stream_url)
        self.stream_thread.frame_received.connect(self.on_frame_received)
        self.stream_thread.connection_status.connect(self.on_connection_status)
        self.stream_thread.start()
        
        # 启动显示定时器
        self.camera_timer = QTimer(self)
        self.camera_timer.timeout.connect(self.update_stream_frame)
        self.camera_timer.start(33)  # ~30 FPS
    
    def on_frame_received(self, jpg_data):
        """收到帧数据"""
        self.current_frame_data = jpg_data
        self.frame_count += 1
    
    def on_connection_status(self, status):
        """连接状态变化"""
        if status == "connected":
            self.is_connected = True
            self.status_value.setText("CONNECTED")
            self.status_value.setStyleSheet("color: #4ade80; border: none;")
            self.status_icon.setText("🟢")
            self.hint_label.setText(f"Stream: {self.stream_url}")
        elif status == "connecting":
            self.status_value.setText("CONNECTING...")
            self.status_value.setStyleSheet("color: #fbbf24; border: none;")
            self.status_icon.setText("🟡")
        elif status.startswith("error"):
            self.is_connected = False
            self.status_value.setText("DISCONNECTED")
            self.status_value.setStyleSheet("color: #ef4444; border: none;")
            self.status_icon.setText("🔴")
            self.hint_label.setText(f"Error: {status[7:]}")
    
    def update_stream_frame(self):
        """更新远程流画面"""
        self.frame_value.setText(str(self.frame_count))
        
        if self.current_frame_data:
            # 将JPEG数据转换为QPixmap
            image = QImage()
            if image.loadFromData(self.current_frame_data):
                # 更新分辨率显示
                self.camera_width = image.width()
                self.camera_height = image.height()
                self.res_value.setText(f"{self.camera_width} x {self.camera_height}")
                
                # 缩放图像以适应显示区域
                pixmap = QPixmap.fromImage(image)
                scaled_pixmap = pixmap.scaled(960, 720, Qt.AspectRatioMode.KeepAspectRatio, 
                                              Qt.TransformationMode.SmoothTransformation)
                self.camera_display.setPixmap(scaled_pixmap)
        else:
            # 显示等待画面
            self.show_waiting_frame()
    
    def show_waiting_frame(self):
        """显示等待连接画面"""
        width, height = 960, 720
        image = QImage(width, height, QImage.Format.Format_RGB32)
        painter = QPainter(image)
        
        image.fill(QColor(13, 13, 26))
        
        # 绘制等待文字
        painter.setPen(QColor(124, 218, 255))
        painter.setFont(QFont("Silkscreen", 32))
        text = "[ CONNECTING TO CAMERA... ]"
        text_width = painter.fontMetrics().horizontalAdvance(text)
        painter.drawText((width - text_width) // 2, height // 2, text)
        
        # 动态圆点
        dots = "." * ((self.frame_count // 10) % 4)
        painter.drawText((width - text_width) // 2 + text_width, height // 2, dots)
        
        painter.end()
        
        pixmap = QPixmap.fromImage(image)
        self.camera_display.setPixmap(pixmap)
        self.frame_count += 1
    
    def set_stream_url(self, url):
        """设置流URL并重新连接"""
        # 停止当前流
        self.stop_simulation()
        
        self.stream_url = url
        self.frame_count = 0
        self.current_frame_data = None
        
        if url:
            self.start_stream()
        else:
            self.start_camera_simulation()
    
    def start_local_camera(self):
        """启动本地摄像头"""
        self.status_value.setText("CONNECTING...")
        self.status_value.setStyleSheet("color: #fbbf24; border: none;")
        self.hint_label.setText(f"打开本地摄像头 /dev/video{self.local_camera_index}...")
        
        # 启动本地摄像头线程
        self.local_camera_thread = LocalCameraThread(self.local_camera_index)
        self.local_camera_thread.frame_received.connect(self.on_local_frame_received)
        self.local_camera_thread.connection_status.connect(self.on_local_camera_status)
        self.local_camera_thread.start()
        
        # 启动显示定时器
        self.camera_timer = QTimer(self)
        self.camera_timer.timeout.connect(self.update_local_camera_frame)
        self.camera_timer.start(33)  # ~30 FPS
    
    def on_local_frame_received(self, frame):
        """收到本地摄像头帧"""
        self.current_frame = frame
        self.frame_count += 1
    
    def on_local_camera_status(self, status):
        """本地摄像头状态变化"""
        if status == "connected":
            self.is_connected = True
            self.status_value.setText("LIVE")
            self.status_value.setStyleSheet("color: #4ade80; border: none;")
            self.status_icon.setText("🟢")
            self.hint_label.setText(f"本地摄像头 /dev/video{self.local_camera_index} | 按 1-6 切换模式")
        elif status == "connecting":
            self.status_value.setText("CONNECTING...")
            self.status_value.setStyleSheet("color: #fbbf24; border: none;")
            self.status_icon.setText("🟡")
        elif status.startswith("error"):
            self.is_connected = False
            self.status_value.setText("ERROR")
            self.status_value.setStyleSheet("color: #ef4444; border: none;")
            self.status_icon.setText("🔴")
            self.hint_label.setText(f"错误: {status[7:]}")
            # 如果打开失败，切换到模拟模式
            print(f"[Camera] 本地摄像头失败: {status}")
            self.start_camera_simulation()
    
    def update_local_camera_frame(self):
        """更新本地摄像头画面"""
        self.frame_value.setText(str(self.frame_count))
        
        if self.current_frame is not None:
            # 获取帧尺寸
            h, w, ch = self.current_frame.shape
            self.camera_width = w
            self.camera_height = h
            self.res_value.setText(f"{w} x {h}")
            
            # 将numpy array转换为QImage
            bytes_per_line = ch * w
            q_image = QImage(self.current_frame.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
            
            # 缩放图像以适应显示区域
            pixmap = QPixmap.fromImage(q_image)
            scaled_pixmap = pixmap.scaled(960, 720, Qt.AspectRatioMode.KeepAspectRatio,
                                          Qt.TransformationMode.SmoothTransformation)
            self.camera_display.setPixmap(scaled_pixmap)
        else:
            # 显示等待画面
            self.show_waiting_frame()
    
    def start_camera_simulation(self):
        """启动摄像头模拟"""
        self.camera_timer = QTimer(self)
        self.camera_timer.timeout.connect(self.update_camera_frame)
        self.camera_timer.start(33)  # ~30 FPS
    
    def update_camera_frame(self):
        """更新模拟的摄像头画面"""
        self.frame_count += 1
        self.frame_value.setText(str(self.frame_count))
        
        # 创建模拟画面
        width, height = 960, 720
        
        # 生成带有一些动态元素的模拟画面
        image = QImage(width, height, QImage.Format.Format_RGB32)
        painter = QPainter(image)
        
        # 深色背景带轻微噪点
        base_color = 20 + random.randint(-5, 5)
        image.fill(QColor(base_color, base_color + 5, base_color + 10))
        
        # 绘制网格
        painter.setPen(QPen(QColor(40, 60, 80), 1))
        grid_size = 60
        for x in range(0, width, grid_size):
            painter.drawLine(x, 0, x, height)
        for y in range(0, height, grid_size):
            painter.drawLine(0, y, width, y)
        
        # 绘制中心十字准星
        painter.setPen(QPen(QColor(124, 218, 255), 2))
        center_x, center_y = width // 2, height // 2
        cross_size = 40
        painter.drawLine(center_x - cross_size, center_y, center_x + cross_size, center_y)
        painter.drawLine(center_x, center_y - cross_size, center_x, center_y + cross_size)
        
        # 绘制圆形标记
        painter.setPen(QPen(QColor(74, 222, 128), 2))
        painter.drawEllipse(center_x - 80, center_y - 80, 160, 160)
        
        # 绘制移动的扫描线
        scan_y = (self.frame_count * 3) % height
        painter.setPen(QPen(QColor(124, 218, 255, 100), 3))
        painter.drawLine(0, scan_y, width, scan_y)
        
        # 绘制角落标记
        corner_size = 50
        painter.setPen(QPen(QColor(251, 191, 36), 2))
        # 左上
        painter.drawLine(10, 10, 10 + corner_size, 10)
        painter.drawLine(10, 10, 10, 10 + corner_size)
        # 右上
        painter.drawLine(width - 10, 10, width - 10 - corner_size, 10)
        painter.drawLine(width - 10, 10, width - 10, 10 + corner_size)
        # 左下
        painter.drawLine(10, height - 10, 10 + corner_size, height - 10)
        painter.drawLine(10, height - 10, 10, height - 10 - corner_size)
        # 右下
        painter.drawLine(width - 10, height - 10, width - 10 - corner_size, height - 10)
        painter.drawLine(width - 10, height - 10, width - 10, height - 10 - corner_size)
        
        # 绘制时间戳
        painter.setPen(QColor(124, 218, 255))
        painter.setFont(QFont("Silkscreen", 16))
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        painter.drawText(20, height - 20, f"SIMULATED | {timestamp}")
        
        # 绘制帧数
        painter.drawText(width - 150, height - 20, f"FRAME: {self.frame_count}")
        
        # 绘制 "NO SIGNAL" 或 "SIMULATED" 文字
        painter.setPen(QColor(251, 191, 36))
        painter.setFont(QFont("Silkscreen", 32))
        text = "[ SIMULATED CAMERA ]"
        text_width = painter.fontMetrics().horizontalAdvance(text)
        painter.drawText((width - text_width) // 2, 50, text)
        
        # 添加一些随机噪点
        painter.setPen(QColor(255, 255, 255, 30))
        for _ in range(50):
            x = random.randint(0, width - 1)
            y = random.randint(0, height - 1)
            painter.drawPoint(x, y)
        
        painter.end()
        
        # 显示图像
        pixmap = QPixmap.fromImage(image)
        self.camera_display.setPixmap(pixmap)
    
    def stop_simulation(self):
        """停止模拟/流/本地摄像头"""
        if hasattr(self, 'camera_timer') and self.camera_timer:
            self.camera_timer.stop()
        if hasattr(self, 'stream_thread') and self.stream_thread:
            self.stream_thread.stop()
            self.stream_thread.wait(1000)
            self.stream_thread = None
        if hasattr(self, 'local_camera_thread') and self.local_camera_thread:
            self.local_camera_thread.stop()
            self.local_camera_thread.wait(1000)
            self.local_camera_thread = None


class RobotContent(QWidget):
    """机器人界面内容（基准尺寸 1080x1920）"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(1080, 1920)
        self.setStyleSheet("background-color: #000000;")
        self.current_mode = RobotMode.DEFAULT
        self.init_ui()
    
    def init_ui(self):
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
        gif_path = os.path.join(SCRIPT_DIR, "Basic_blink.gif")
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
        
        # ═══ 状态面板（绝对定位，覆盖整个区域）═══
        self.status_panel = StatusPanel(self)
        self.status_panel.hide()
        
        # ═══ 地图面板 ═══
        self.map_container = QWidget(self)
        self.map_container.setFixedSize(1080, 1920)
        self.map_container.setStyleSheet("background-color: #000000;")
        map_layout = QVBoxLayout(self.map_container)
        map_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # 上方弹性空间
        map_layout.addStretch(1)
        
        # 地图标题
        map_title = QLabel("MAP")
        map_title_font = QFont("Silkscreen", 48)
        map_title_font.setBold(True)
        map_title.setFont(map_title_font)
        map_title.setStyleSheet("color: #7CDAFF;")
        map_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        map_layout.addWidget(map_title)
        
        map_layout.addSpacing(50)
        
        # 地图图片
        self.map_label = QLabel()
        self.map_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        map_path = os.path.join(SCRIPT_DIR, "Map.png")
        if os.path.exists(map_path):
            pixmap = QPixmap(map_path)
            # 等比例缩放，最大宽度 980
            scaled_pixmap = pixmap.scaledToWidth(980, Qt.TransformationMode.SmoothTransformation)
            if scaled_pixmap.height() > 1600:
                scaled_pixmap = pixmap.scaledToHeight(1600, Qt.TransformationMode.SmoothTransformation)
            self.map_label.setPixmap(scaled_pixmap)
        else:
            self.map_label.setText("Map.png not found")
            self.map_label.setStyleSheet("color: #ef4444; font-size: 24px;")
        map_layout.addWidget(self.map_label)
        
        # 下方弹性空间
        map_layout.addStretch(1)
        self.map_container.hide()
        
        # ═══ 摄像头面板 ═══
        # 默认使用本地摄像头 /dev/video0，如果失败会自动切换到模拟模式
        self.camera_panel = CameraPanel(self, stream_url=None, local_camera_index=0, use_local_camera=True)
        self.camera_panel.hide()
        
        # ═══ 对话面板（显示用户说的话和机器人回复）═══
        self.conversation_panel = QWidget(self)
        self.conversation_panel.setFixedSize(1080, 1920)
        self.conversation_panel.setStyleSheet("background-color: #000000;")
        conv_layout = QVBoxLayout(self.conversation_panel)
        conv_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        conv_layout.setContentsMargins(50, 100, 50, 100)
        conv_layout.setSpacing(50)
        
        # 用户说的话（上方）
        self.user_text_label = QLabel("")
        self.user_text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.user_text_label.setWordWrap(True)
        user_font = QFont("Silkscreen", 36)
        self.user_text_label.setFont(user_font)
        self.user_text_label.setStyleSheet("color: #888888;")
        self.user_text_label.setFixedWidth(980)
        conv_layout.addWidget(self.user_text_label)
        
        conv_layout.addStretch(1)
        
        # 机器人回复（中间，大字）
        self.robot_text_label = QLabel("")
        self.robot_text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.robot_text_label.setWordWrap(True)
        robot_font = QFont("Silkscreen", 56)
        robot_font.setBold(True)
        self.robot_text_label.setFont(robot_font)
        self.robot_text_label.setStyleSheet("color: #7CDAFF;")
        self.robot_text_label.setFixedWidth(980)
        conv_layout.addWidget(self.robot_text_label)
        
        conv_layout.addStretch(1)
        
        # 状态提示（底部）
        self.conv_status_label = QLabel("🎤 Listening...")
        self.conv_status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        status_font = QFont("Silkscreen", 24)
        self.conv_status_label.setFont(status_font)
        self.conv_status_label.setStyleSheet("color: #4ade80;")
        conv_layout.addWidget(self.conv_status_label)
        
        self.conversation_panel.hide()
        
        # ═══ 实验室选择面板 ═══
        self.lab_select_panel = LabSelectPanel(self)
        self.lab_select_panel.lab_selected.connect(self._on_lab_selected)
        self.lab_select_panel.back_clicked.connect(lambda: self.set_mode(RobotMode.DEFAULT))
        self.lab_select_panel.hide()
        
        # ═══ 实验室详情面板 ═══
        self.lab_detail_panel = LabDetailPanel(self)
        self.lab_detail_panel.question_selected.connect(self._on_question_selected)
        self.lab_detail_panel.back_clicked.connect(lambda: self.set_mode(RobotMode.LAB_SELECT))
        self.lab_detail_panel.hide()
        
        # ═══ 问答对话面板 ═══
        self.qa_chat_panel = QAChatPanel(self)
        self.qa_chat_panel.back_clicked.connect(lambda: self.set_mode(RobotMode.LAB_DETAIL))
        self.qa_chat_panel.hide()
        
        # 3秒后切换到默认眼睛模式
        QTimer.singleShot(3000, self.show_default_mode)
    
    def _on_lab_selected(self, lab_num: int):
        """处理实验室选择"""
        self.lab_detail_panel.set_lab(lab_num)
        self.set_mode(RobotMode.LAB_DETAIL)
    
    def _on_question_selected(self, lab_name: str, section_name: str, question_num: int):
        """处理问题选择"""
        # 设置问题路径和内容
        section_display = section_name.upper().replace("_", " ")
        path = f"{lab_name}/{section_display}/Q{question_num}"
        
        # 示例问题（可以根据实际数据替换）
        questions = {
            ("power_supply", 1): "DRAW A DIAGRAM OF THE SETUP TO READ DC VOLTAGE WITH A MULTIMETER (DC VOLTAGE: >>). THE DIAGRAM SHOULD SHOW WHICH COMPONENTS ARE USED, WITH LINES SHOWING HOW THEY ARE CONNECTED.",
            ("power_supply", 2): "WHAT IS THE MAXIMUM VOLTAGE OUTPUT OF THE POWER SUPPLY?",
            ("power_supply", 3): "HOW DO YOU SET THE MULTIMETER TO MEASURE DC VOLTAGE?",
            ("power_supply", 4): "WHAT SAFETY PRECAUTIONS SHOULD YOU TAKE?",
            ("oscilloscope", 1): "DRAW A DIAGRAM SHOWING HOW TO CONNECT AN OSCILLOSCOPE TO MEASURE A SIGNAL.",
            ("oscilloscope", 2): "WHAT IS THE FUNCTION OF THE SIGNAL GENERATOR?",
            ("oscilloscope", 3): "HOW DO YOU ADJUST THE TIME BASE ON AN OSCILLOSCOPE?",
        }
        
        question_text = questions.get((section_name, question_num), f"Question {question_num} content here...")
        
        self.qa_chat_panel.set_question(path, question_num, question_text)
        
        # 只显示初始问题
        self.qa_chat_panel.clear_chat()
        self.qa_chat_panel.add_message("DO YOU HAVE ANY ISSUE DRAWING THE DIAGRAM?", is_user=False)
        
        self.set_mode(RobotMode.QA_CHAT)
    
    def show_default_mode(self):
        """显示默认眼睛模式"""
        self.welcome_label.hide()
        self.eyes_label.show()
        self.eyes_movie.start()
        self.set_mode(RobotMode.DEFAULT)
    
    def set_mode(self, mode: RobotMode):
        """设置机器人模式"""
        self.current_mode = mode
        
        # 先隐藏所有面板
        self.status_panel.hide()
        self.map_container.hide()
        self.camera_panel.hide()
        self.conversation_panel.hide()
        self.lab_select_panel.hide()
        self.lab_detail_panel.hide()
        self.qa_chat_panel.hide()
        
        if mode == RobotMode.STATUS:
            # 显示状态面板
            self.eyes_label.hide()
            self.speech_label.hide()
            self.status_panel.show()
        elif mode == RobotMode.MAP:
            # 显示地图
            self.eyes_label.hide()
            self.speech_label.hide()
            self.map_container.show()
        elif mode == RobotMode.CAMERA:
            # 显示摄像头
            self.eyes_label.hide()
            self.speech_label.hide()
            self.camera_panel.show()
        elif mode == RobotMode.CONVERSATION:
            # 显示对话面板
            self.eyes_label.hide()
            self.speech_label.hide()
            self.conversation_panel.show()
        elif mode == RobotMode.LAB_SELECT:
            # 显示实验室选择面板
            self.eyes_label.hide()
            self.speech_label.hide()
            self.lab_select_panel.show()
        elif mode == RobotMode.LAB_DETAIL:
            # 显示实验室详情面板
            self.eyes_label.hide()
            self.speech_label.hide()
            self.lab_detail_panel.show()
        elif mode == RobotMode.QA_CHAT:
            # 显示问答对话面板
            self.eyes_label.hide()
            self.speech_label.hide()
            self.qa_chat_panel.show()
        else:
            # 显示眼睛
            self.eyes_label.show()
            self.eyes_movie.start()
            
            if mode == RobotMode.DEFAULT:
                self.speech_label.hide()
            elif mode == RobotMode.COMING:
                self.speech_label.setText("I AM COMING")
                self.speech_label.show()
            elif mode == RobotMode.LISTENING:
                self.speech_label.setText("I AM LISTENING")
                self.speech_label.show()
            elif mode == RobotMode.FOLLOW:
                self.speech_label.setText("FOLLOW ME")
                self.speech_label.show()
    
    def set_user_text(self, text: str):
        """设置用户说的话"""
        self.user_text_label.setText(f'"{text}"')
    
    def set_robot_text(self, text: str):
        """设置机器人回复"""
        self.robot_text_label.setText(text)
    
    def set_conversation_status(self, status: str):
        """设置对话状态"""
        self.conv_status_label.setText(status)
    
    def get_mode(self) -> RobotMode:
        """获取当前模式"""
        return self.current_mode
    
    def get_status_panel(self) -> StatusPanel:
        """获取状态面板"""
        return self.status_panel
    
    def get_camera_panel(self) -> CameraPanel:
        """获取摄像头面板"""
        return self.camera_panel
    
    def get_lab_select_panel(self) -> LabSelectPanel:
        """获取实验室选择面板"""
        return self.lab_select_panel
    
    def get_lab_detail_panel(self) -> LabDetailPanel:
        """获取实验室详情面板"""
        return self.lab_detail_panel
    
    def get_qa_chat_panel(self) -> QAChatPanel:
        """获取问答对话面板"""
        return self.qa_chat_panel
    
    def set_camera_stream(self, stream_url: str):
        """设置摄像头流URL"""
        self.camera_panel.set_stream_url(stream_url)
    
    def add_qa_message(self, text: str, is_user: bool = False):
        """添加问答消息"""
        self.qa_chat_panel.add_message(text, is_user)


class ScalableGraphicsView(QGraphicsView):
    """可自适应缩放的视图"""
    
    def __init__(self, scene, parent=None):
        super().__init__(scene, parent)
        self.setStyleSheet("background-color: #000000; border: none;")
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setRenderHints(self.renderHints())
        
        # 基准尺寸
        self.base_width = 1080
        self.base_height = 1920
    
    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit_content()
    
    def fit_content(self):
        """根据窗口大小自适应缩放内容"""
        view_width = self.viewport().width()
        view_height = self.viewport().height()
        
        if view_width <= 0 or view_height <= 0:
            return
        
        # 计算等比例缩放因子
        scale_w = view_width / self.base_width
        scale_h = view_height / self.base_height
        scale = min(scale_w, scale_h)
        
        # 应用缩放
        self.resetTransform()
        self.scale(scale, scale)
        
        # 居中显示
        self.centerOn(self.base_width / 2, self.base_height / 2)


class RobotUI(QMainWindow):
    
    def __init__(self):
        super().__init__()
        self.init_ui()
        
    def init_ui(self):
        self.setWindowTitle("DOGU & GIX")
        self.resize(540, 960)
        self.setMinimumSize(270, 480)
        self.setStyleSheet("QMainWindow { background-color: #000000; }")
        
        # 创建场景和内容
        self.scene = QGraphicsScene()
        self.content = RobotContent()
        self.proxy = self.scene.addWidget(self.content)
        
        # 设置场景大小
        self.scene.setSceneRect(0, 0, 1080, 1920)
        
        # 创建可缩放视图
        self.view = ScalableGraphicsView(self.scene)
        self.setCentralWidget(self.view)
    
    # ═══ 模式切换方法（供外部调用）═══
    def set_mode_default(self):
        """切换到默认眼睛模式"""
        self.content.set_mode(RobotMode.DEFAULT)
    
    def set_mode_coming(self):
        """切换到 I AM COMING 模式"""
        self.content.set_mode(RobotMode.COMING)
    
    def set_mode_listening(self):
        """切换到 I AM LISTENING 模式"""
        self.content.set_mode(RobotMode.LISTENING)
    
    def set_mode_follow(self):
        """切换到 FOLLOW ME 模式"""
        self.content.set_mode(RobotMode.FOLLOW)
    
    def set_mode_status(self):
        """切换到系统状态模式"""
        self.content.set_mode(RobotMode.STATUS)
    
    def set_mode_map(self):
        """切换到地图模式"""
        self.content.set_mode(RobotMode.MAP)
    
    def set_mode_camera(self):
        """切换到摄像头模式"""
        self.content.set_mode(RobotMode.CAMERA)
    
    def set_mode_conversation(self):
        """切换到对话模式"""
        self.content.set_mode(RobotMode.CONVERSATION)
    
    def set_mode_lab_select(self):
        """切换到实验室选择模式"""
        self.content.set_mode(RobotMode.LAB_SELECT)
    
    def set_mode_lab_detail(self):
        """切换到实验室详情模式"""
        self.content.set_mode(RobotMode.LAB_DETAIL)
    
    def set_mode_qa_chat(self):
        """切换到问答对话模式"""
        self.content.set_mode(RobotMode.QA_CHAT)
    
    def add_qa_message(self, text: str, is_user: bool = False):
        """添加问答消息"""
        self.content.add_qa_message(text, is_user)
    
    def set_user_text(self, text: str):
        """设置用户说的话（在对话模式显示）"""
        self.content.set_user_text(text)
    
    def set_robot_text(self, text: str):
        """设置机器人回复（在对话模式显示）"""
        self.content.set_robot_text(text)
    
    def set_conversation_status(self, status: str):
        """设置对话状态提示"""
        self.content.set_conversation_status(status)
    
    def get_current_mode(self) -> RobotMode:
        """获取当前模式"""
        return self.content.get_mode()
    
    # ═══ 状态设置方法（供外部调用）═══
    def set_battery(self, level: int):
        """设置电池电量 (0-100)"""
        self.content.get_status_panel().set_battery(level)
    
    def set_mic_status(self, status: bool):
        """设置麦克风状态"""
        self.content.get_status_panel().set_mic_status(status)
    
    def set_video_status(self, status: bool):
        """设置摄像头状态"""
        self.content.get_status_panel().set_video_status(status)
    
    def set_wave_detected(self, detected: bool):
        """设置招手检测状态"""
        self.content.get_status_panel().set_wave_detected(detected)
    
    def set_camera_stream(self, stream_url: str):
        """设置摄像头流URL
        
        参数:
            stream_url: MJPEG流地址，例如 "http://192.168.1.100:8080/video_feed"
                        如果为None或空字符串，则使用模拟模式
        """
        self.content.set_camera_stream(stream_url if stream_url else None)
    
    def keyPressEvent(self, event):
        key = event.key()
        
        if key == Qt.Key.Key_Escape:
            if self.isFullScreen():
                self.showNormal()
            else:
                self.close()
        elif key == Qt.Key.Key_F or key == Qt.Key.Key_F11:
            if self.isFullScreen():
                self.showNormal()
            else:
                self.showFullScreen()
        # 模式切换快捷键
        elif key == Qt.Key.Key_1:
            self.set_mode_default()
        elif key == Qt.Key.Key_2:
            self.set_mode_coming()
        elif key == Qt.Key.Key_3:
            self.set_mode_listening()
        elif key == Qt.Key.Key_4:
            self.set_mode_follow()
        elif key == Qt.Key.Key_5:
            self.set_mode_status()
        elif key == Qt.Key.Key_6:
            self.set_mode_map()
        elif key == Qt.Key.Key_7:
            self.set_mode_camera()
        elif key == Qt.Key.Key_8:
            self.set_mode_conversation()
        elif key == Qt.Key.Key_9:
            self.set_mode_lab_select()
        elif key == Qt.Key.Key_0:
            self.set_mode_lab_detail()


def main(wake_mode="openai"):
    """
    主函数
    
    参数:
        wake_mode: 唤醒词检测模式，'openai' 或 'openwakeword'
    """
    # 尝试从 config.py 读取 API Key
    try:
        from config import OPENAI_API_KEY
        if OPENAI_API_KEY and OPENAI_API_KEY != "在这里填入你的API Key":
            os.environ["OPENAI_API_KEY"] = OPENAI_API_KEY
            print(f"API Key loaded: {OPENAI_API_KEY[:8]}...")
    except ImportError:
        pass
    
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    window = RobotUI()
    window.show()
    
    # 尝试启动语音功能
    voice_enabled = False
    try:
        import subprocess
        
        # 根据参数选择导入的模块
        if wake_mode == "openwakeword":
            from voice_assistant_oww import VoiceAssistant
            wake_word_hint = "Say 'iroi' to wake up"
            print(f"\nUsing openWakeWord mode for wake word detection")
        else:
            from voice_assistant import VoiceAssistant
            wake_word_hint = "Say 'Hi DOGU' to wake up"
            print(f"\nUsing OpenAI Whisper mode for wake word detection")
        
        # 检查 arecord 是否可用
        try:
            result = subprocess.run(['which', 'arecord'], capture_output=True, text=True)
            arecord_available = result.returncode == 0
        except:
            arecord_available = False
        
        # 检查 API Key（从 config.py 或环境变量）
        # 注意：即使使用 openWakeWord 进行本地唤醒，后续的语音识别和 GPT-Audio 仍需要 API Key
        api_key_available = os.getenv("OPENAI_API_KEY") or (
            hasattr(__import__('config', fromlist=['OPENAI_API_KEY']), 'OPENAI_API_KEY') and
            __import__('config', fromlist=['OPENAI_API_KEY']).OPENAI_API_KEY and
            __import__('config', fromlist=['OPENAI_API_KEY']).OPENAI_API_KEY != "在这里填入你的API Key"
        )
        
        if arecord_available and api_key_available:
            voice = VoiceAssistant()
            
            # 对于 openWakeWord 模式，检查模型是否加载成功
            if wake_mode == "openwakeword" and not voice.oww_model:
                print("\nWarning: openWakeWord model not loaded, voice feature will be unavailable")
                print("   Please check:")
                print("   1) openwakeword library is correctly installed: pip install openwakeword")
                print("   2) Model file exists: /workspace/DOOOGU/model/eyeroeee.onnx")
                print("   3) Base models are downloaded")
                voice_enabled = False
            else:
                # 连接语音信号到UI
                def on_wake_word(recognized_text):
                    print(f"🔔 Wake word detected! (recognized: {recognized_text})")
                    window.set_mode_conversation()
                    # 显示实际识别到的唤醒词文本
                    window.set_user_text(recognized_text)
                    window.set_robot_text("Hi! How can I help you today!")
                    window.set_conversation_status("🎤 Listening...")
                
                def on_speech_recognized(text):
                    window.set_user_text(text)
                    window.set_robot_text("...")
                    window.set_conversation_status("🤔 Thinking...")
                
                def on_response_ready(response):
                    print(f"🤖 Response: {response}")
                    window.set_robot_text(response)
                    window.set_conversation_status("🔊 Speaking...")
                
                def on_speaking_finished():
                    window.set_conversation_status("🎤 Listening...")
                
                voice.wake_word_detected.connect(on_wake_word)
                voice.speech_recognized.connect(on_speech_recognized)
                voice.response_ready.connect(on_response_ready)
                voice.speaking_finished.connect(on_speaking_finished)
                
                # 延迟启动语音
                QTimer.singleShot(4000, lambda: voice.start_listening(audio_mode=True))
                
                voice_enabled = True
                print(f"\nVoice feature enabled! {wake_word_hint}")
        else:
            if not arecord_available:
                print("\nWarning: Voice feature unavailable: arecord not installed")
                print("   Run: sudo apt install alsa-utils")
            if not api_key_available:
                print("\nWarning: Voice feature unavailable: Please set OPENAI_API_KEY in config.py")
    except ImportError as e:
        print(f"\nWarning: Voice module loading failed: {e}")
        import traceback
        traceback.print_exc()
    
    print("\nControl keys:")
    print("   1-8 - Switch modes (Default/Coming/Listening/Follow/Status/Map/Camera/Conversation)")
    print("   9   - Lab selection")
    print("   0   - Lab details")
    print("   F/F11 - Fullscreen")
    print("   ESC - Exit")
    if voice_enabled:
        print(f"\n{wake_word_hint}!\n")
    
    sys.exit(app.exec())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="DOGU Robot UI")
    parser.add_argument(
        "--wake-mode",
        choices=["openai", "openwakeword"],
        default="openai",
        help="Wake word detection mode: 'openai' (Whisper-based) or 'openwakeword' (local model). Default: openai"
    )
    args = parser.parse_args()
    main(wake_mode=args.wake_mode)
