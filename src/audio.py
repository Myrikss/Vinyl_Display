import io
import numpy as np
import sounddevice as sd
from scipy.io.wavfile import write

SAMPLE_RATE = 44100
CHANNELS = 1


def list_audio_devices() -> None:
    """Prints available input devices so you can select your PC mic or Pi USB card."""
    print(sd.query_devices())


def is_audio_playing(threshold: float = 0.01, check_duration: float = 1.0, device=None) -> bool:
    """Samples 1 second of audio to check if RMS volume exceeds the silence threshold."""
    recording = sd.rec(
        int(check_duration * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=CHANNELS,
        dtype="float32",
        device=device,
    )
    sd.wait()
    rms = float(np.sqrt(np.mean(np.square(recording))))
    return rms > threshold


def record_clip(duration: int = 6, device=None) -> bytes:
    """Records an audio clip into an in-memory WAV byte buffer."""
    recording = sd.rec(
        int(duration * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=CHANNELS,
        dtype="int16",
        device=device,
    )
    sd.wait()

    wav_buffer = io.BytesIO()
    write(wav_buffer, SAMPLE_RATE, recording)
    return wav_buffer.getvalue()