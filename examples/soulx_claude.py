"""SoulX-Claude wrapper — mirrors javis_claude.py pattern.

Usage:
    python examples/soulx-claude.py "write a hello world function"
    ./soulx-claude.py "explain quantum entanglement"
"""

import os
import sys
import subprocess
import threading
import queue
import re

_PLUGINS_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PLUGINS_ROOT not in sys.path:
    sys.path.insert(0, _PLUGINS_ROOT)

from core.avatar_pipeline import SoulXAvatarPipeline

MAX_CHARS = int(os.environ.get("SOULX_MAX_CHARS", "500"))


def _truncate(text: str, max_chars: int = MAX_CHARS) -> str:
    if len(text) <= max_chars:
        return text
    m = re.search(r'.{0,%d}[.!?]\s' % (max_chars - 20), text)
    if m:
        return m.group(0).strip()
    return text[:max_chars].rsplit(None, 1)[0] + "…"


def _stream_output(proc, q):
    """Stream stdout to terminal while building full output."""
    full = []
    for line in iter(proc.stdout.readline, ""):
        print(line, end="")
        sys.stdout.flush()
        full.append(line)
    q.put("".join(full))


def run_soulx_claude(prompt: str):
    """Run Claude Code with SoulX avatar streaming."""
    # Find Claude binary
    claude_bin = os.environ.get("CLAUDE_BIN", "claude")

    print(f"\n[soulx-claude] Prompt: {prompt}\n")

    # Start avatar pipeline
    pipeline = SoulXAvatarPipeline()

    # Run Claude in background, stream to avatar
    proc = subprocess.Popen(
        [claude_bin, "-p", prompt],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )

    q = queue.Queue()
    t = threading.Thread(target=_stream_output, args=(proc, q))
    t.start()

    # Wait for completion
    ret = proc.wait()
    t.join()

    full_output = q.get()

    # Avatar on final response
    # Try to extract assistant message from output
    text = _truncate(full_output)
    if text:
        print(f"\n[soulx-claude] Rendering avatar for response…", file=sys.stderr)
        try:
            pipeline.render(text, mode="final")
        except Exception as e:
            print(f"[soulx-claude] Avatar error: {e}", file=sys.stderr)

    return ret


if __name__ == "__main__":
    prompt = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else input("Prompt: ")
    sys.exit(run_soulx_claude(prompt))