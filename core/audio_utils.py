"""Audio utility functions."""

import os
import subprocess
from typing import Optional


def convert_audio(input_path: str, output_path: Optional[str] = None, target_sample_rate: int = 16000) -> str:
    """
    Convert audio to WAV at 16kHz — SoulX wav2vec2 requirement.

    Args:
        input_path: Source audio file
        output_path: Target WAV path (auto-generated if None)
        target_sample_rate: Target sample rate (default 16kHz)

    Returns:
        Path to converted WAV file
    """
    if output_path is None:
        base = os.path.splitext(input_path)[0]
        output_path = base + ".wav"

    try:
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", input_path,
                "-ar", str(target_sample_rate),
                "-ac", "1",
                "-c:a", "pcm_s16le",
                output_path,
            ],
            check=True,
            capture_output=True,
        )
    except subprocess.CalledProcessError:
        raise RuntimeError(f"ffmpeg failed to convert {input_path}")
    except FileNotFoundError:
        raise RuntimeError("ffmpeg not found — install ffmpeg to use SoulX")

    return output_path


def normalize_audio(input_path: str, output_path: Optional[str] = None, target_db: float = -20.0) -> str:
    """Normalize audio loudness to target dB."""
    if output_path is None:
        base = os.path.splitext(input_path)[0]
        output_path = base + "_norm.wav"

    try:
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", input_path,
                "-af", f"volume={target_db}dB",
                output_path,
            ],
            check=True,
            capture_output=True,
        )
    except Exception:
        return input_path  # Skip normalization if ffmpeg unavailable

    return output_path