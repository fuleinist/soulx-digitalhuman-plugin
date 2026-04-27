"""OpenClaw integration — SoulX avatar hook."""

import os
import threading
from typing import Optional

# Import the core pipeline
from core.avatar_pipeline import SoulXAvatarPipeline


class SoulXHook:
    """
    OpenClaw agent hook for SoulX digital human.
    Mirrors JavisHook's notify() pattern; extends with avatar rendering.
    """

    def __init__(
        self,
        tts_engine: str = "auto",
        avatar_engine: str = "flashtalk",
        mode: str = "final",
        skip_avatar: bool = False,
        auto_preview: bool = True,
        **kwargs,
    ):
        self.mode = mode or os.environ.get("SOULX_MODE", "final")
        self.pipeline = SoulXAvatarPipeline(
            tts_engine=tts_engine,
            avatar_engine=avatar_engine,
            skip_avatar=skip_avatar,
            auto_preview=auto_preview,
            **kwargs,
        )

    def notify(self, message: str, priority: str = "normal", async_mode: bool = True):
        """
        Called by the agent on each message.
        Mirrors JavisHook.notify() but adds avatar rendering.

        Args:
            message: Text content to speak and show
            priority: "normal" | "high" — high skips any queue
            async_mode: If True, render in background thread
        """
        if not message or len(message.strip()) < 2:
            return

        if async_mode:
            t = self.pipeline.render_async(message)
            return t
        else:
            return self.pipeline.render(message, mode=self.mode)

    def notify_stream(self, text_chunk: str):
        """Called for each chunk in stream mode."""
        self.notify(text_chunk, async_mode=True)

    def shutdown(self):
        """Clean up resources."""
        pass  # Future: stop GPU processes