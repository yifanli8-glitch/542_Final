#!/usr/bin/env python3
"""
临时修复脚本 - 测试 UI 显示是否工作
直接测试 QAChatPanel 的 add_message 功能
"""
import sys
from PyQt6.QtWidgets import QApplication

# 添加路径
sys.path.insert(0, '/home/dogu/robot_workspace/DOOOGU')

from robot_ui import RobotUI, RobotMode

def test_ui_display():
    """测试 UI 显示"""
    print("Testing UI display...")
    
    app = QApplication(sys.argv)
    window = RobotUI()
    window.show()
    
    # 切换到 QA Chat 模式
    print("Switching to QA Chat mode...")
    window.content.set_mode(RobotMode.QA_CHAT)
    
    # 等待一下
    from PyQt6.QtCore import QTimer
    
    def add_test_messages():
        print("\n=== Adding test messages ===")
        
        # 添加用户消息
        print("Adding user message...")
        window.add_qa_message("How do I measure DC voltage?", is_user=True)
        
        # 添加机器人回复
        def add_bot_reply():
            print("Adding bot reply...")
            window.add_qa_message("To measure DC voltage, first plug the red probe into the far right socket...", is_user=False)
            print("✅ Messages added! Check the UI window.")
        
        QTimer.singleShot(1000, add_bot_reply)
    
    QTimer.singleShot(2000, add_test_messages)
    
    print("\nUI window opened. Messages will be added in 2-3 seconds.")
    print("Check if messages appear in the QA Chat panel.")
    print("Press Ctrl+C to exit.\n")
    
    sys.exit(app.exec())

if __name__ == "__main__":
    test_ui_display()
