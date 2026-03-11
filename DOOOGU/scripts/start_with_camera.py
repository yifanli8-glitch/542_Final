#!/usr/bin/env python3
"""
启动UI并连接远程摄像头

使用方法:
    python3 scripts/start_with_camera.py --stream-url http://机器人IP:8080/video_feed
    
示例:
    python3 scripts/start_with_camera.py --stream-url http://192.168.1.100:8080/video_feed
"""

import sys
import os
import argparse

# 添加父目录到 Python 路径，以便导入项目模块
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from PyQt6.QtWidgets import QApplication
from robot_ui import RobotUI


def main():
    parser = argparse.ArgumentParser(description='DOGU UI with Remote Camera')
    parser.add_argument('--stream-url', type=str, default=None,
                        help='Remote camera MJPEG stream URL (e.g., http://192.168.1.100:8080/video_feed)')
    args = parser.parse_args()
    
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    window = RobotUI()
    
    # 如果提供了流URL，设置摄像头流
    if args.stream_url:
        print(f"📷 Connecting to camera stream: {args.stream_url}")
        window.set_camera_stream(args.stream_url)
    else:
        print("📷 No stream URL provided, using simulated camera")
        print("   Use --stream-url to connect to a remote camera")
    
    window.show()
    
    print("\n🎮 Controls:")
    print("   1 - Default mode")
    print("   2 - I AM COMING")
    print("   3 - I AM LISTENING")
    print("   4 - FOLLOW ME")
    print("   5 - System Status")
    print("   6 - Map")
    print("   7 - Camera View")
    print("   F/F11 - Fullscreen")
    print("   ESC - Exit\n")
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

