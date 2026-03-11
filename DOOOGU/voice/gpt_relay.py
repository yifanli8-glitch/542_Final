import asyncio
import numpy as np
import logging


logger = logging.getLogger("gpt_relay")


class GPTRelay:
    def __init__(self, audio_stream):
        self.audio_stream = audio_stream

    async def enqueue_audio(self, queue: asyncio.Queue):
        """
        Consume AudioFrame objects from a distributor queue and play them.
        """
        while True:
            try:
                frame = await queue.get()
                if frame is None:
                    break
                pcm_arr = frame.to_ndarray().astype("int16")
                pcm_arr = self.normalize_audio(pcm_arr)
                pcm_bytes = pcm_arr.tobytes()
                cleaned_bytes = self.remove_silence(pcm_bytes, 0)
                self.audio_stream.push_nowait(cleaned_bytes)
            except Exception as e:
                logger.error("Audio enqueue stopped: %s", e)
                break

    def remove_silence(self, pcm_bytes: bytes, threshold: int = 500) -> bytes:
        samples = np.frombuffer(pcm_bytes, dtype=np.int16)
        mask = np.abs(samples) > threshold
        non_silent_samples = samples[mask]
        return non_silent_samples.tobytes() if len(non_silent_samples) else pcm_bytes

    def normalize_audio(
        self, pcm: np.ndarray, target_rms: float = 0.05, max_gain: float = 10.0
    ) -> np.ndarray:
        if len(pcm) == 0:
            return pcm
        pcm_float = pcm.astype(np.float32) / 32768.0
        rms = np.sqrt(np.mean(pcm_float**2))
        if rms < 1e-6:
            return pcm
        gain = min(max_gain, target_rms / rms)
        pcm_float *= gain
        pcm_float = np.clip(pcm_float, -1.0, 1.0)
        return (pcm_float * 32767).astype(np.int16)
