#!/usr/bin/env python3
"""
Status Listener - Monitors /dogu/status and launches robot_ui when arrived
"""

import os
import sys
import subprocess
import time
import json

# Set ROS environment before importing rospy
os.environ.setdefault('ROS_MASTER_URI', 'http://192.168.42.78:11311')
os.environ.setdefault('ROS_IP', '192.168.42.88')

import rospy
from std_msgs.msg import String


class StatusListener:
    def __init__(self):
        self.ui_process = None
        self.ui_running = False
        
        rospy.init_node('status_listener', anonymous=True)
        rospy.Subscriber('/dogu/status', String, self.status_callback)
        
        print("=" * 50)
        print("Status Listener Started")
        print("Waiting for 'arrived' on /dogu/status...")
        print("=" * 50)
    
    def status_callback(self, msg):
        raw = msg.data.strip()
        print(f"[STATUS] Received: {raw}")
        
        # Parse JSON format: {"state": "arrived"}
        try:
            data = json.loads(raw)
            status = data.get("state", "").lower()
        except json.JSONDecodeError:
            # Fallback: treat as plain string
            status = raw.lower()
        
        if status == "arrived" and not self.ui_running:
            print("\n" + "=" * 50)
            print("ARRIVED detected! Launching robot_ui.py...")
            print("=" * 50 + "\n")
            self.launch_ui()
    
    def launch_ui(self):
        if self.ui_running:
            print("UI already running, skipping...")
            return
        
        try:
            self.ui_running = True
            # Run in foreground so we can see the output
            cmd = [
                'python3',
                '/workspace/DOOOGU/robot_ui.py',
                '--wake-mode', 'openwakeword'
            ]
            print(f"Running: {' '.join(cmd)}")
            self.ui_process = subprocess.Popen(cmd)
            print(f"UI launched with PID: {self.ui_process.pid}")
        except Exception as e:
            print(f"Error launching UI: {e}")
            self.ui_running = False
    
    def run(self):
        try:
            rospy.spin()
        except KeyboardInterrupt:
            print("\nShutting down...")
            if self.ui_process:
                self.ui_process.terminate()


if __name__ == '__main__':
    listener = StatusListener()
    listener.run()
