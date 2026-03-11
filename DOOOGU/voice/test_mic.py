#!/usr/bin/env python3
"""
测试麦克风是否能正常工作（使用 arecord）
"""
import asyncio
import sys
from mic_stream_arecord import MicrophoneStreamArecord
import config

async def test_mic():
    print("=" * 60)
    print("测试麦克风（arecord 版本）")
    print("=" * 60)
    
    input_settings = {
        "rate": config.AUDIO["rate"],
        "channels": config.AUDIO["channels"],
        "chunk_size": config.AUDIO["chunk_size"],
        "input_gain": config.AUDIO.get("input_gain", 1.0),
        "minimum_volume": 0.0,
    }
    
    device_name = getattr(config, 'MIC_DEVICE_NAME', 'hw:2,0')
    print(f"📢 麦克风设备: {device_name}")
    print(f"   采样率: {input_settings['rate']} Hz")
    print(f"   通道数: {input_settings['channels']}")
    print(f"   块大小: {input_settings['chunk_size']}")
    print()
    
    try:
        print("🎤 正在启动麦克风...")
        mic_track = MicrophoneStreamArecord(
            mic_settings=input_settings,
            device_name=device_name,
            audio_stream=None,
        )
        
        print("✅ 麦克风已启动")
        print("\n正在接收音频帧（5秒）...")
        print("请对着麦克风说话...\n")
        
        frame_count = 0
        start_time = asyncio.get_event_loop().time()
        
        while asyncio.get_event_loop().time() - start_time < 5.0:
            frame = await mic_track.recv()
            frame_count += 1
            
            # 每秒显示一次进度
            if frame_count % 50 == 0:
                elapsed = asyncio.get_event_loop().time() - start_time
                print(f"  已接收 {frame_count} 帧 ({elapsed:.1f}秒)")
        
        print(f"\n✅ 测试完成！总共接收 {frame_count} 帧")
        print("   麦克风工作正常！")
        
        mic_track.stop()
        
    except FileNotFoundError:
        print("❌ 错误：arecord 命令未找到")
        print("   请安装: sudo apt install alsa-utils")
        sys.exit(1)
    except PermissionError:
        print("❌ 错误：没有麦克风访问权限")
        sys.exit(1)
    except Exception as e:
        print(f"❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(test_mic())
