#!/usr/bin/env python3
"""
摄像头流服务器 - 在机器人上运行
将摄像头画面通过HTTP MJPEG流传输

使用方法:
    python3 camera_stream_server.py --camera-path /dev/video91 --port 8080
"""

import cv2
import argparse
from flask import Flask, Response, jsonify
import threading
import time

app = Flask(__name__)

# 全局变量
camera = None
frame_lock = threading.Lock()
current_frame = None
camera_info = {
    "width": 0,
    "height": 0,
    "fps": 0,
    "status": "disconnected"
}


def capture_frames(camera_path):
    """持续捕获摄像头帧"""
    global camera, current_frame, camera_info
    
    print(f"正在连接摄像头: {camera_path}")
    camera = cv2.VideoCapture(camera_path)
    
    if not camera.isOpened():
        print(f"无法打开摄像头: {camera_path}")
        camera_info["status"] = "error"
        return
    
    # 获取摄像头信息
    camera_info["width"] = int(camera.get(cv2.CAP_PROP_FRAME_WIDTH))
    camera_info["height"] = int(camera.get(cv2.CAP_PROP_FRAME_HEIGHT))
    camera_info["fps"] = int(camera.get(cv2.CAP_PROP_FPS))
    camera_info["status"] = "connected"
    
    print(f"摄像头已连接: {camera_info['width']}x{camera_info['height']} @ {camera_info['fps']}fps")
    
    while True:
        success, frame = camera.read()
        if success:
            with frame_lock:
                current_frame = frame.copy()
        else:
            time.sleep(0.01)


def generate_frames():
    """生成MJPEG流"""
    global current_frame
    
    while True:
        with frame_lock:
            if current_frame is None:
                time.sleep(0.03)
                continue
            frame = current_frame.copy()
        
        # 编码为JPEG
        ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
        if not ret:
            continue
        
        # 生成MJPEG帧
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
        
        time.sleep(0.03)  # ~30fps


@app.route('/')
def index():
    """首页"""
    return '''
    <html>
    <head><title>Robot Camera Stream</title></head>
    <body style="background:#000;margin:0;display:flex;justify-content:center;align-items:center;height:100vh;">
        <img src="/video_feed" style="max-width:100%;max-height:100%;">
    </body>
    </html>
    '''


@app.route('/video_feed')
def video_feed():
    """视频流端点"""
    return Response(generate_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')


@app.route('/info')
def info():
    """摄像头信息端点"""
    return jsonify(camera_info)


def main():
    parser = argparse.ArgumentParser(description='摄像头流服务器')
    parser.add_argument('--camera-path', type=str, default='/dev/video91',
                        help='摄像头设备路径')
    parser.add_argument('--port', type=int, default=8080,
                        help='HTTP服务端口')
    parser.add_argument('--host', type=str, default='0.0.0.0',
                        help='监听地址')
    args = parser.parse_args()
    
    # 启动摄像头捕获线程
    capture_thread = threading.Thread(target=capture_frames, args=(args.camera_path,), daemon=True)
    capture_thread.start()
    
    # 等待摄像头连接
    time.sleep(1)
    
    print(f"\n🎥 摄像头流服务器启动")
    print(f"📡 访问地址: http://{args.host}:{args.port}")
    print(f"📺 视频流: http://{args.host}:{args.port}/video_feed")
    print(f"ℹ️  信息: http://{args.host}:{args.port}/info\n")
    
    app.run(host=args.host, port=args.port, threaded=True)


if __name__ == '__main__':
    main()

