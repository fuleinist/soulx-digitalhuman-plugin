"""TTS engine registry — mirrors Javis pattern."""

import os
from typing import Optional


def get_tts_engine(name: str = "auto", **kwargs):
    """
    Get TTS engine by name, with auto-detection.

    Engines:
        minimax  — MiniMax Speech 2.8 HD
        melotts  — MeloTTS (offline, multi-lang)
        edge     — Microsoft Edge TTS (free)
        auto     — detect: edge > melotts > minimax

    Returns engine instance with `.speak(text, return_path=False)` interface.
    """
    name = name.lower()
    if name == "auto":
        name = _detect_engine()

    if name == "minimax":
        from .minimax_engine import MiniMaxEngine
        return MiniMaxEngine(**kwargs)

    if name == "melotts":
        from .melotts_engine import MeloTTSEngine
        return MeloTTSEngine(**kwargs)

    if name == "edge":
        from .edge_tts_engine import EdgeTTSEngine
        return EdgeTTSEngine(**kwargs)

    raise ValueError(f"Unknown TTS engine: {name}")


def _detect_engine() -> str:
    """Pick the best available TTS engine."""
    # Check env override first
    env = os.environ.get("SOULX_TTS_ENGINE", "").lower()
    if env in ("minimax", "melotts", "edge"):
        return env

    # Prefer Edge (free, no API key)
    try:
        from .edge_tts_engine import EdgeTTSEngine
        EdgeTTSEngine().speak("test", return_path=True)
        return "edge"
    except Exception:
        pass

    # Fall back to MeloTTS (offline)
    try:
        from .melotts_engine import MeloTTSEngine
        e = MeloTTSEngine()
        e.speak("test", return_path=True)
        return "melotts"
    except Exception:
        pass

    # Last resort: MiniMax (requires API key)
    return "minimax"