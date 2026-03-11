# DOGU Robot Project

DOGU 机器人交互系统 - 基于 PyQt6 的多模态交互界面，支持语音、视觉和导航功能。

## 📁 项目结构

```
DOOOGU/
├── 📦 核心模块
│   ├── robot_ui.py              # 主UI入口，基于PyQt6的机器人界面
│   ├── ros_command.py            # ROS命令控制接口
│   ├── voice_assistant.py        # 基础语音助手（OpenAI Whisper）
│   ├── voice_assistant_rag.py    # 带RAG的语音助手（知识库问答）
│   ├── voice_assistant_oww.py    # OpenWakeWord本地唤醒词检测
│   ├── command_parser.py         # 语音命令解析器
│   ├── techrag_integration.py    # TechRAG集成模块
│   ├── config.py                 # 配置文件（需自行创建，包含API密钥）
│   └── requirements.txt          # Python依赖清单
│
├── 🚀 scripts/                   # 启动脚本
│   ├── start_with_camera.py      # 启动UI+远程摄像头
│   ├── start_with_voice.py       # 启动UI+语音交互
│   └── camera_stream_server.py   # 摄像头MJPEG流服务器
│
├── 🧪 tests/                     # 测试文件
│   ├── test_api.py               # OpenAI API连接测试
│   ├── test_mic.py               # 麦克风和语音识别测试
│   └── test_wakeword_files.py    # 唤醒词检测测试
│
├── 📚 docs/                      # 文档
│   ├── README_DOCKER.md          # Docker部署说明
│   ├── README_VOICE_RUN.md       # 语音功能运行指南
│   └── REFACTOR_FINAL.md         # 代码重构说明
│
├── 🗄️ backup/                    # 备份/旧版本
│   └── robot_ui_ori.py           # 旧版UI（已废弃）
│
├── 🎨 ui/                        # UI组件
│   ├── panels/                   # 各种界面面板
│   ├── widgets/                  # UI小部件
│   ├── Basic_blink.gif           # 眼睛动画
│   └── Map.png                   # 地图图片
│
├── 🤖 TechRAG/                   # RAG知识库系统
│   ├── docs/                     # 知识文档
│   ├── main.py                   # RAG主程序
│   └── requirements.txt          # RAG依赖
│
├── 🧠 model/                     # 模型文件
│   └── eyeroeee.tflite           # 唤醒词模型
│
├── 📊 history/                   # 历史记录/日志
│
└── 🎤 voice_file/                # 语音测试文件
```

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API Key

创建 `config.py` 文件：

```python
# config.py
OPENAI_API_KEY = "你的OpenAI API密钥"
```

### 3. 运行主程序

**基础UI界面：**
```bash
python3 robot_ui.py
```

**带摄像头：**
```bash
python3 scripts/start_with_camera.py --stream-url http://机器人IP:8080/video_feed
```

**带语音交互：**
```bash
python3 scripts/start_with_voice.py
```

**运行摄像头服务器（在机器人上）：**
```bash
python3 scripts/camera_stream_server.py --camera-path /dev/video0 --port 8080
```

## 🎮 控制键

| 按键 | 功能 |
|------|------|
| 1 | 默认模式（眼睛动画） |
| 2 | I AM COMING 模式 |
| 3 | I AM LISTENING 模式 |
| 4 | FOLLOW ME 模式 |
| 5 | 系统状态面板 |
| 6 | 地图显示 |
| 7 | 摄像头视图 |
| 8 | 对话模式 |
| 9 | 实验室选择 |
| 0 | 实验室详情 |
| F/F11 | 全屏切换 |
| ESC | 退出 |

## 🧪 测试

```bash
# 测试 OpenAI API 连接
python3 tests/test_api.py

# 测试麦克风
python3 tests/test_mic.py

# 测试唤醒词
python3 tests/test_wakeword_files.py
```

## 📚 更多文档

- [Docker部署说明](docs/README_DOCKER.md)
- [语音功能指南](docs/README_VOICE_RUN.md)
- [代码重构说明](docs/REFACTOR_FINAL.md)

## 🛠️ 技术栈

- **界面**: PyQt6
- **语音识别**: OpenAI Whisper API
- **语音合成**: OpenAI TTS API
- **唤醒词**: OpenWakeWord (本地) / Whisper (云端)
- **知识库**: TechRAG (RAG系统)
- **视觉**: OpenCV
- **机器人控制**: ROS 2

## 📝 开发说明

- 核心模块保持在项目根目录，便于相互引用
- 启动脚本统一放在 `scripts/` 目录
- 测试文件统一放在 `tests/` 目录
- 文档统一放在 `docs/` 目录
- UI组件模块化在 `ui/` 目录

## ⚠️ 注意事项

1. `config.py` 包含敏感信息，已加入 `.gitignore`，请勿提交到版本控制
2. 运行启动脚本时，建议从项目根目录运行
3. 语音功能需要麦克风和扬声器支持
4. 摄像头功能需要摄像头设备或远程流地址

## 📄 License

[待添加]

## 👥 贡献者

[待添加]
