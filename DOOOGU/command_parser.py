#!/usr/bin/env python3
"""
命令解析器
将用户语音转换为结构化命令
"""

import re
import json
from typing import Optional, Dict, Any


# 导航点映射
WAYPOINT_MAP = {
    # 数字表达
    "one": "W1", "1": "W1", "point one": "W1", "point 1": "W1",
    "two": "W2", "2": "W2", "point two": "W2", "point 2": "W2",
    "three": "W3", "3": "W3", "point three": "W3", "point 3": "W3",
    "four": "W4", "4": "W4", "point four": "W4", "point 4": "W4",
    "five": "W5", "5": "W5", "point five": "W5", "point 5": "W5",
    # 直接名称
    "w1": "W1", "w2": "W2", "w3": "W3", "w4": "W4", "w5": "W5",
}

# 命令模式
COMMAND_PATTERNS = [
    # 导航命令
    (r"go to (?:point )?(.+)", "navigate"),
    (r"move to (?:point )?(.+)", "navigate"),
    (r"navigate to (?:point )?(.+)", "navigate"),
    (r"take me to (?:point )?(.+)", "navigate"),
    # 来找用户
    (r"come to me", "move_to_user"),
    (r"come here", "move_to_user"),
    (r"find me", "move_to_user"),
    # 停止
    (r"stop", "stop"),
    (r"halt", "stop"),
]


def parse_command(text: str) -> Optional[Dict[str, Any]]:
    """
    解析用户语音文本，返回结构化命令
    
    Args:
        text: 用户说的话
    
    Returns:
        命令字典，如 {"type": "navigate", "target": "W3"}
        无法解析返回 None
    """
    if not text:
        return None
    
    text = text.lower().strip()
    
    for pattern, cmd_type in COMMAND_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            if cmd_type == "navigate":
                # 提取目标点
                target_text = match.group(1).strip().lower()
                target = _resolve_waypoint(target_text)
                if target:
                    return {"type": "navigate", "target": target}
            elif cmd_type in ("move_to_user", "stop"):
                return {"type": cmd_type}
    
    return None


def _resolve_waypoint(text: str) -> Optional[str]:
    """解析导航点名称"""
    text = text.lower().strip()
    
    # 直接匹配
    if text in WAYPOINT_MAP:
        return WAYPOINT_MAP[text]
    
    # 尝试提取数字
    for key, value in WAYPOINT_MAP.items():
        if key in text:
            return value
    
    return None


def command_to_json(command: Dict[str, Any]) -> str:
    """将命令转换为 JSON 字符串"""
    return json.dumps(command)


# 测试
if __name__ == "__main__":
    test_cases = [
        "go to point three",
        "go to W3",
        "move to point 2",
        "navigate to point one",
        "come to me",
        "stop",
        "take me to point four",
        "hello",  # 无法解析
    ]
    
    print("Command Parser Test")
    print("=" * 40)
    for text in test_cases:
        result = parse_command(text)
        print(f"'{text}' -> {result}")
