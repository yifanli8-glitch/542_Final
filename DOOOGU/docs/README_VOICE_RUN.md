# 运行 voice_assistant_oww.py 指南

## 前置条件

1. **Docker 容器已启动**
2. **API Key 已配置**（在 `config.py` 中）
3. **麦克风设备可用**

## 运行步骤

### 方式 1：直接运行（推荐用于测试）

#### 1. 进入 Docker 容器

```bash
cd /home/dogu/robot_workspace
./scripts/docker_ros.sh shell
```

#### 2. 进入项目目录并安装依赖

```bash
cd /workspace/DOOOGU

# 安装依赖（如果还没安装）
pip3 install -r requirements.txt
```

#### 3. 检查配置

确保 `config.py` 中有正确的 `OPENAI_API_KEY`，或者设置环境变量：

```bash
export OPENAI_API_KEY='your-api-key-here'
```

#### 4. 运行程序

```bash
python3 voice_assistant_oww.py
```

### 方式 2：在 Docker 容器外运行（需要 X11 转发）

如果需要在容器外运行（例如需要 GUI），需要先配置 X11：

```bash
# 在主机上配置 X11
xhost +local:docker

# 然后进入容器
./scripts/docker_ros.sh shell

# 设置 DISPLAY
export DISPLAY=:0

# 运行程序
cd /workspace/DOOOGU
python3 voice_assistant_oww.py
```

## 使用说明

1. **启动后**：程序会开始监听，等待唤醒词 "iroi"
2. **说唤醒词**：当检测到 "iroi" 时，会播放提示音
3. **提问**：唤醒后说出你的问题
4. **获取回答**：RAG 系统会根据 `TechRAG/docs/` 中的文档内容回答
5. **完成**：回答完成后程序会自动退出（测试模式）

## 工作流程

```
唤醒词检测 ("iroi")
    ↓
播放提示音 ("Which task do you want me to help with?")
    ↓
用户提问（语音）
    ↓
Whisper 转文字
    ↓
RAG 查询（基于 docs/ 内容）
    ↓
TTS 转语音
    ↓
播放回答
    ↓
完成对话
```

## 故障排查

### 1. 找不到 TechRAG 模块

确保 `TechRAG` 目录在正确位置：
```bash
ls -la /workspace/DOOOGU/TechRAG/docs/
```

### 2. 麦克风无法访问

检查 ALSA 设备：
```bash
arecord -l  # 列出所有录音设备
```

修改 `config.py` 中的 `MIC_DEVICE_NAME` 为正确的设备名。

### 3. API Key 错误

确保 `config.py` 中的 `OPENAI_API_KEY` 正确，或设置环境变量：
```bash
export OPENAI_API_KEY='sk-...'
```

### 4. 文档未加载

检查 `TechRAG/docs/` 目录是否有 markdown 文件：
```bash
ls -la /workspace/DOOOGU/TechRAG/docs/*.md
```

## 注意事项

- 程序运行在测试模式下，完成一轮对话后会自动退出
- 如果需要持续监听，需要修改代码中的退出逻辑
- 确保网络连接正常（需要访问 OpenAI API）
- RAG 系统会在启动时加载所有文档，如果文档很多可能需要一些时间
