# SoulX Digital Human Plugin

Audio-driven digital human plugin for OpenClaw and Claude Code — powered by SoulX-FlashTalk.

## Quick Start

```bash
# Install Claude Code hook
python claude_hooks/install.py

# Configure environment
cp .env.example .env
# Edit .env with your MINIMAX_API_KEY if using MiniMax TTS

# Run demo
python examples/basic_stream.py

# Run with Claude wrapper
python examples/soulx_claude.py "explain quantum entanglement"
```

## Architecture

- `core/avatar_pipeline.py` — Text → Audio → Avatar orchestrator
- `engines/` — Swappable TTS (MiniMax, MeloTTS, Edge-TTS) + SoulX avatar engine
- `openclaw_integration/` — OpenClaw agent hook (SoulXHook)
- `claude_hooks/` — Claude Code stop-event hook + install script
- `examples/` — Demos and Claude wrapper

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `SOULX_MODEL_DIR` | `~/.soulx/models` | Model download location |
| `SOULX_GPU_IDS` | `0` | Comma-separated GPU IDs |
| `SOULX_CPU_OFFLOAD` | `0` | Enable CPU offload for <64GB VRAM |
| `SOULX_MODE` | `final` | `final` or `stream` |
| `SOULX_TTS_ENGINE` | `auto` | `auto`, `minimax`, `melotts`, `edge` |
| `SOULX_MAX_CHARS` | `500` | Truncation limit |
| `SOULX_SKIP_AVATAR` | `0` | Set `1` for TTS-only mode |
| `SOULX_PREVIEW` | `1` | Auto-open generated video |

## TTS Engine Selection

```python
from core.avatar_pipeline import SoulXAvatarPipeline

# Auto-detect best engine (Edge → MeloTTS → MiniMax)
pipeline = SoulXAvatarPipeline()

# Force specific engine
pipeline = SoulXAvatarPipeline(tts_engine="edge")
pipeline = SoulXAvatarPipeline(tts_engine="melotts", language="zh")
pipeline = SoulXAvatarPipeline(tts_engine="minimax")
```

## Avatar Generation

```python
from core.avatar_pipeline import SoulXAvatarPipeline

pipeline = SoulXAvatarPipeline()

# Synchronous render
video_path = pipeline.render("Hello, I am your AI assistant!")

# Async render with callback
def on_done(path):
    print(f"Avatar ready: {path}")

pipeline.render_async("Hello!", callback=on_done)
```