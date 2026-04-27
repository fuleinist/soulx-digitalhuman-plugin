"""SoulX Digital Human Plugin — Core Pipeline."""

import os
import re
import subprocess
import threading
import uuid
from pathlib import Path
from typing import Optional, Callable

MODEL_DIR = os.environ.get("SOULX_MODEL_DIR", os.path.join(os.path.dirname(__file__), "../models"))
DEFAULT_OUT_DIR = os.path.join(os.path.dirname(__file__), "../output")
MAX_CHARS = int(os.environ.get("SOULX_MAX_CHARS", "500"))


def _truncate(text: str, max_chars: int = MAX_CHARS) -> str:
    """Truncate text to max_chars, splitting on sentence boundary."""
    if len(text) <= max_chars:
        return text
    # Try sentence boundary first
    m = re.search(r'.{0,%d}[.!?]\s' % (max_chars - 20), text)
    if m:
        return m.group(0).strip()
    return text[:max_chars].rsplit(None, 1)[0] + "…"


class SoulXAvatarPipeline:
    """
    Text → Audio → Avatar pipeline.
    Mirrors JavisHook's notify() pattern but extends to video output.
    """

    def __init__(
        self,
        tts_engine: str = "auto",
        avatar_engine: str = "flashtalk",
        output_dir: Optional[str] = None,
        skip_avatar: bool = False,
        auto_preview: bool = True,
        **kwargs,
    ):
        self.output_dir = output_dir or DEFAULT_OUT_DIR
        os.makedirs(self.output_dir, exist_ok=True)

        self.skip_avatar = skip_avatar or os.environ.get("SOULX_SKIP_AVATAR") == "1"
        self.auto_preview = auto_preview and not self.skip_avatar

        # Lazy-load engines to avoid import errors on missing deps
        self._tts_engine_name = tts_engine
        self._tts_kwargs = kwargs
        self._avatar_kwargs = kwargs
        self._avatar_engine_name = avatar_engine

        self._tts = None
        self._avatar = None

    @property
    def tts(self):
        if self._tts is None:
            from engines.registry import get_tts_engine
            self._tts = get_tts_engine(self._tts_engine_name, **self._tts_kwargs)
        return self._tts

    @property
    def avatar(self):
        if self._avatar is None:
            from engines.flashtalk_engine import SoulXFlashTalkEngine
            self._avatar = SoulXFlashTalkEngine(**self._avatar_kwargs)
        return self._avatar

    def render(self, text: str, mode: str = "final", output_path: Optional[str] = None) -> str:
        """
        Render avatar from text.

        Args:
            text: Text to speak and show
            mode: "stream" (yield frames) or "final" (single video)
            output_path: Optional explicit output path

        Returns:
            Path to generated avatar video file
        """
        text = _truncate(text)

        if self.skip_avatar:
            audio_path = self.tts.speak(text, return_path=True)
            return audio_path

        # 1. Generate audio from text
        audio_path = self.tts.speak(text, return_path=True)

        # 2. Generate avatar video (audio-driven)
        if output_path is None:
            output_path = os.path.join(self.output_dir, f"avatar_{uuid.uuid4().hex[:8]}.mp4")

        video_path = self.avatar.generate(audio_path=audio_path, output_path=output_path, mode=mode)

        if self.auto_preview and os.path.exists(video_path):
            self._open_video(video_path)

        return video_path

    def render_async(self, text: str, callback: Optional[Callable[[str], None]] = None):
        """Non-blocking render with optional callback(video_path)."""
        def _render():
            path = self.render(text, mode="final")
            if callback:
                callback(path)

        t = threading.Thread(target=_render)
        t.start()
        return t

    def _open_video(self, path: str):
        """Open video with default viewer."""
        try:
            if os.name == "nt":
                os.startfile(path)
            elif os.name == "posix":
                subprocess.Popen(["xdg-open", path])
        except Exception:
            pass