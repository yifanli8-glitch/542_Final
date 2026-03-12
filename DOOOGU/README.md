# DOGU Robot Project (Clean Submission)

This is a clean course-submission version focused on the active runtime path:

- Main command: `python3 robot_ui.py --voice-mode realtime_tts`
- Priority scope: realtime voice QA + navigation-related logic

## Project Structure

```text
DOOOGU/
├── robot_ui.py
├── tts_player.py
├── command_parser.py
├── ros_command.py
├── requirements.txt
├── ui/
├── voice/
│   ├── realtime_voice_assistant_rag.py
│   ├── realtime_fc/
│   ├── local_peer.py
│   ├── mic_stream_arecord.py
│   ├── audio_distributor.py
│   ├── rag_retriever.py
│   └── rag_config.py
├── model/
├── scripts/
│   ├── camera_stream_server.py
│   ├── start_with_camera.py
│   └── install_audio_deps.sh
└── docs/
```

## Quick Start

```bash
pip install -r requirements.txt
python3 robot_ui.py --voice-mode realtime_tts
```

## Navigation-Related Files

- `command_parser.py`: voice-command parsing (for commands like `navigate`)
- `ros_command.py`: ROS command dispatch (for waypoint navigation)
- `ui/panels/map_panel.py` and `ui/Map.png`: map display UI

## Keyboard Controls

- `1` Default
- `2` I AM COMING
- `3` I AM LISTENING
- `4` FOLLOW ME
- `5` Status
- `6` Map
- `7` Camera
- `8` Conversation
- `9` Lab Select
- `0` Lab Detail
- `F/F11` Fullscreen
- `ESC` Exit
