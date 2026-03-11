#!/bin/bash
# 安装音频播放依赖

echo "================================"
echo "Installing Audio Dependencies"
echo "================================"
echo

# 安装 mpg123
echo "Installing mpg123 (MP3 player)..."
sudo apt update
sudo apt install -y mpg123

# 验证安装
echo
echo "Verifying installation..."
if command -v mpg123 &> /dev/null; then
    echo "✅ mpg123 installed successfully"
    mpg123 --version
else
    echo "❌ mpg123 installation failed"
    exit 1
fi

echo
echo "✅ All audio dependencies installed!"
echo
echo "You can now run: python3 robot_ui.py"
