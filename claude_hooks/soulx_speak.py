"""Claude Code hook — avatar + TTS on Stop event.

Install:
    ln -s "$(pwd)/claude_hooks/soulx_speak.py" ~/.claude/hooks/
    # or
    python claude_hooks/install.py
"""

import os
import sys
import re

# Add plugin root to path
_PLUGINS_ROOT = os.path.dirname(os.path.abspath(__file__))
for _root in [os.path.join(_PLUGINS_ROOT, ".."), _PLUGINS_ROOT]:
    if _root not in sys.path:
        sys.path.insert(0, os.path.normpath(_root))

from core.avatar_pipeline import SoulXAvatarPipeline

# Max chars before truncation (matches Javis default)
MAX_CHARS = int(os.environ.get("SOULX_MAX_CHARS", "500"))

# Skip avatar (TTS only mode)
SKIP_AVATAR = os.environ.get("SOULX_SKIP_AVATAR") == "1"

# Auto-open generated video
AUTO_PREVIEW = os.environ.get("SOULX_PREVIEW", "1") != "0"


def _extract_assistant_text() -> str:
    """Read the last assistant message from Claude's output."""
    # The hook receives last_assistant_message via env var in some Claude versions
    # or we parse from stdin
    raw = os.environ.get("CLAUDE_LAST_ASSISTANT_MESSAGE", "")
    if raw:
        return raw

    # Claude Code hook passes message via stdin
    if not sys.stdin.isatty():
        try:
            import json
            data = json.loads(sys.stdin.read())
            return data.get("last_assistant_message", "")
        except Exception:
            pass

    return ""


def _truncate(text: str, max_chars: int = MAX_CHARS) -> str:
    if len(text) <= max_chars:
        return text
    m = re.search(r'.{0,%d}[.!?]\s' % (max_chars - 20), text)
    if m:
        return m.group(0).strip()
    return text[:max_chars].rsplit(None, 1)[0] + "…"


def _open_video(path: str):
    if not os.path.exists(path):
        return
    try:
        if os.name == "nt":
            os.startfile(path)
        else:
            os.system(f'xdg-open "{path}" >/dev/null 2>&1 &')
    except Exception:
        pass


def on_stop():
    """Called when Claude stops. Render avatar + speak."""
    text = _extract_assistant_text()
    if not text or len(text.strip()) < 2:
        return

    text = _truncate(text)
    print(f"[SoulX] Rendering avatar for: {text[:80]}{'…' if len(text) > 80 else ''}", file=sys.stderr)

    try:
        pipeline = SoulXAvatarPipeline(skip_avatar=SKIP_AVATAR, auto_preview=AUTO_PREVIEW)
        video_path = pipeline.render(text, mode="final")
        if AUTO_PREVIEW and video_path and os.path.exists(video_path):
            _open_video(video_path)
            print(f"[SoulX] Avatar: {video_path}", file=sys.stderr)
    except Exception as e:
        print(f"[SoulX] Error: {e}", file=sys.stderr)


if __name__ == "__main__":
    on_stop()