"""Claude Code hook installer.

Usage:
    python claude_hooks/install.py
    python claude_hooks/install.py --uninstall
"""

import os
import sys
import argparse
from pathlib import Path

HOOK_SRC = Path(__file__).resolve()
HOOK_LINK = Path.home() / ".claude" / "hooks" / "soulx_speak.py"
CLAUDE_DIR = Path.home() / ".claude"
HOOKS_DIR = CLAUDE_DIR / "hooks"


def install():
    HOOKS_DIR.mkdir(parents=True, exist_ok=True)
    if HOOK_LINK.exists() or HOOK_LINK.is_symlink():
        HOOK_LINK.unlink()
    os.symlink(str(HOOK_SRC), str(HOOK_LINK))
    print(f"Installed SoulX hook → {HOOK_LINK}")
    print("Configure: set SOULX_* env vars or copy .env.example → .env")


def uninstall():
    if HOOK_LINK.is_symlink() or HOOK_LINK.exists():
        HOOK_LINK.unlink()
        print(f"Uninstalled: {HOOK_LINK}")
    else:
        print(f"Not installed: {HOOK_LINK}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--uninstall", action="store_true")
    args = parser.parse_args()

    if args.uninstall:
        uninstall()
    else:
        install()