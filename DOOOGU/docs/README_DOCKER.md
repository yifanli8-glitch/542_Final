# DOOOGU UI 系统 - Docker 使用指南

## 概述

DOOOGU 是一个基于 PyQt6 的机器人交互界面系统，已集成到 Docker 环境中。

## 前置要求

1. **Docker 容器已启动**：
   ```bash
   cd /home/dogu/robot_workspace
   ./scripts/docker_ros.sh start
   ```

2. **X11 显示配置**（如果还没配置）：
   ```bash
   xhost +local:docker
   ```

## 使用方式

### 方式 1：分开运行（推荐用于开发）

#### 步骤 1：启动摄像头流服务器

在容器内的**第一个终端**：

```bash
# 进入容器
./scripts/docker_ros.sh shell

# 启动摄像头服务器
cd /workspace/DOOOGU
python3 camera_stream_server.py --camera-path /dev/video91 --port 8080

# 或者使用便捷脚本
/workspace/scripts/start_dogu_camera_server.sh
```

服务器启动后会显示：
```
🎥 摄像头流服务器启动
📡 访问地址: http://0.0.0.0:8080
📺 视频流: http://0.0.0.0:8080/video_feed
ℹ️  信息: http://0.0.0.0:8080/info
```

#### 步骤 2：启动 UI

在容器内的**第二个终端**（新开一个终端进入容器）：

```bash
# 进入容器（新终端）
./scripts/docker_ros.sh shell

# 启动 UI
cd /workspace/DOOOGU
python3 start_with_camera.py --stream-url http://localhost:8080/video_feed

# 或者使用便捷脚本
STREAM_URL=http://localhost:8080/video_feed /workspace/scripts/start_dogu_ui.sh
```

### 方式 2：使用本地摄像头（不通过流服务器）

如果不想使用流服务器，可以直接使用本地摄像头：

```bash
cd /workspace/DOOOGU
python3 start_with_camera.py
```

UI 会自动尝试打开 `/dev/video0`。

## 控制说明

UI 启动后，可以使用以下按键：

- `1` - 默认模式（眼睛动画）
- `2` - I AM COMING（招手检测）
- `3` - I AM LISTENING（语音监听）
- `4` - FOLLOW ME（跟随模式）
- `5` - 系统状态
- `6` - 地图
- `7` - 摄像头视图
- `8` - 对话模式
- `F` 或 `F11` - 全屏
- `ESC` - 退出

## 摄像头设备

默认使用 `/dev/video91`，可以通过参数修改：

```bash
# 修改摄像头设备
python3 camera_stream_server.py --camera-path /dev/video0 --port 8080
```

## 网络访问

由于使用 `network_mode: host`，摄像头流服务器可以从容器外访问：

- 容器内：`http://localhost:8080/video_feed`
- 容器外：`http://<主机IP>:8080/video_feed`

## 故障排查

### 1. UI 无法显示

- 检查 X11 配置：`xhost +local:docker`
- 检查 DISPLAY 环境变量：`echo $DISPLAY`
- 测试 X11：`xeyes`（如果安装了）

### 2. 摄像头无法打开

- 检查设备是否存在：`ls -la /dev/video*`
- 检查权限：确保容器有访问权限
- 尝试其他设备：`/dev/video0`, `/dev/video1` 等

### 3. Flask 服务器无法启动

- 检查端口是否被占用：`netstat -tuln | grep 8080`
- 检查摄像头设备路径是否正确

## 开发提示

- 代码修改会立即生效（因为目录已挂载）
- 修改后直接重新运行脚本即可
- 无需重启容器
