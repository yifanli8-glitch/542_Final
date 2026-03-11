import pyaudio


def get_audio_device_by_name(name: str):
    audio = pyaudio.PyAudio()
    device_count = audio.get_device_count()
    for i in range(device_count):
        try:
            device_info = audio.get_device_info_by_index(i)
            if name.lower() in device_info["name"].lower():
                return i
        except Exception:
            continue
    return None


def get_audio_device_by_index(idx: int | None):
    if idx is None:
        return None
    audio = pyaudio.PyAudio()
    try:
        audio.get_device_info_by_index(idx)
        return idx
    except Exception:
        return None
