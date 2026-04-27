"""Minimal avatar streaming demo."""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.avatar_pipeline import SoulXAvatarPipeline


def demo(text: str = "Hello! I am your AI assistant with an animated avatar."):
    print("SoulX Avatar Pipeline Demo")
    print(f"Text: {text}")

    pipeline = SoulXAvatarPipeline(auto_preview=True)

    print("Rendering avatar…")
    video_path = pipeline.render(text, mode="final")

    print(f"Output: {video_path}")
    return video_path


if __name__ == "__main__":
    demo()