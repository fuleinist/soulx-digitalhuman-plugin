# SoulX-DigitalHuman-Plugin — Build Plan

## Context: What We Learned from Javis-TTS-Plugin

The javis-tts-plugin proved a successful pattern:
- **Claude Code hook** (`javis_speak.py`) triggers TTS on `Stop` events, reading the last assistant message.
- **Claude wrapper** (`javis_claude.py`) runs the real `claude` binary with streaming TTS in parallel.
- **OpenClaw skill** (`.openclaw/skills/javis-tts/`) installs via `clawhub install` and exposes `javis_hook.py` as an agent utility.
- **TTS engine abstraction** (`engines/`) supports MiniMax, MeloTTS, Chatterbox, SAPI — swappable via env var.

For digital human, the pipeline is broader: **text → audio → avatar video**. We replicate the integration pattern but add a new media layer.

---

## Architecture Overview

```
User input (text/speech)
       │
       ▼
┌─────────────────┐     ┌──────────────────────────────────┐
│  OpenClaw Agent │────▶│  SoulX Digital Human Plugin       │
│  (Claude Code)  │     │                                  │
└────────┬────────┘     │  ┌────────────┐  ┌────────────┐  │
         │              │  │ TTS Engine │  │ Avatar Gen │  │
         │              │  │ (MiniMax/  │─▶│ SoulX-     │  │
         │              │  │  MeloTTS)  │  │ FlashTalk  │  │
         │              │  └────────────┘  └────────────┘  │
         │              │         │              │         │
         ▼              ▼         ▼              ▼         │
┌─────────────────┐     ┌──────────────────────────────────┐
│ OpenClaw Skill  │◀────│  Hook: on each agent message      │
│ javis-avatars   │     │  → extract text                  │
└─────────────────┘     │  → generate audio via TTS         │
         │              │  → generate avatar via SoulX      │
         ▼              │  → display/preview                 │
┌─────────────────┐     └──────────────────────────────────┘
│ CLAUDE HOOK     │
│ on Stop event   │
└─────────────────┘
```

**Two modes** (mirrors Javis):
- **Stream mode** — avatar updates in real-time as agent thinks/writes
- **Final mode** — avatar appears once Claude finishes and speaks the summary

---

## Repository Structure

```
soulx-digitalhuman-plugin/
├── README.md
├── pyproject.toml
├── requirements.txt
├── .env.example
│
├── core/                          # Core pipeline
│   ├── __init__.py
│   ├── avatar_pipeline.py         # Text → Audio → Avatar orchestration
│   ├── tts_engine.py              # TTS abstraction (MiniMax/MeloTTS/Edge-TTS)
│   ├── avatar_engine.py           # SoulX-FlashTalk API wrapper
│   └── audio_utils.py             # Audio preprocessing (resample, normalize)
│
├── openclaw_integration/          # OpenClaw agent hooks
│   ├── __init__.py
│   ├── soulx_hook.py              # JavisHook-style hook class
│   ├── skill/                     # OpenClaw skill package
│   │   ├── SKILL.md               # Skill manifest + usage instructions
│   │   ├── skill.json            # clawhub manifest
│   │   ├── install.sh             # Optional: model download helper
│   │   └── config.json           # Per-user config (api keys, GPU selection)
│   └── agent_mixins.py           # JavisAgentMixin-style mixin for custom agents
│
├── claude_hooks/                  # Claude Code hooks
│   ├── soulx_speak.py             # Stop hook: avatar + TTS on completion
│   ├── soulx_thinking.py          # (optional) Think hook: low-res avatar during thinking
│   └── install.py                 # Hook install script
│
├── engines/                       # Swappable engine implementations
│   ├── __init__.py
│   ├── registry.py               # get_engine() — matches Javis pattern
│   ├── minimax_engine.py        # MiniMax Speech 2.8 HD TTS
│   ├── melotts_engine.py         # MeloTTS (offline, multi-language)
│   ├── edge_tts_engine.py        # Microsoft Edge TTS (free, no API key)
│   └── flashtalk_engine.py       # SoulX-FlashTalk avatar generation
│
├── models/                        # Local model storage (git-lfs or download script)
│   ├── download_models.sh        # Download SoulX-FlashTalk + wav2vec2 from HuggingFace
│   └── .gitkeep
│
├── examples/                      # Usage examples
│   ├── basic_stream.py           # Minimal avatar streaming demo
│   ├── openclaw_agent.py         # OpenClaw agent with avatar output
│   └── soulx_claude.py          # SoulX-Claude wrapper (mirrors javis_claude.py)
│
└── tests/
    ├── test_pipeline.py
    ├── test_tts_engines.py
    └── test_avatar_engine.py
```

---

## Core Modules Detail

### `core/avatar_pipeline.py` — The Main Orchestrator

```python
class SoulXAvatarPipeline:
    """
    Text → Audio → Avatar pipeline.
    Mirrors JavisHook's notify() pattern but extends to video output.
    """

    def __init__(self, tts_engine="auto", avatar_engine="flashtalk", **kwargs):
        self.tts = get_tts_engine(tts_engine, **kwargs)
        self.avatar = SoulXFlashTalkEngine(**kwargs)

    def render(self, text: str, mode: str = "final") -> str:
        """
        Render avatar from text.

        Args:
            text: Text to speak and show
            mode: "stream" (yield frames) or "final" (single video)

        Returns:
            Path to generated avatar video file
        """
        # 1. Generate audio from text
        audio_path = self.tts.speak(text, return_path=True)

        # 2. Generate avatar video (audio-driven)
        video_path = self.avatar.generate(audio_path=audio_path, mode=mode)

        return video_path

    def render_async(self, text: str, callback=None):
        """Non-blocking render with optional callback(video_path)."""
        import threading
        def _render():
            path = self.render(text, mode="final")
            if callback:
                callback(path)
        threading.Thread(target=_render).start()
```

### `core/avatar_engine.py` — SoulX-FlashTalk Wrapper

```python
class SoulXFlashTalkEngine:
    """
    Python wrapper for SoulX-FlashTalk inference.

    Supports:
    - Single GPU (64GB VRAM) with optional CPU offload
    - Multi-GPU (8xH800) for real-time 32 FPS
    - Streaming mode with frame yield
    """

    def __init__(self, model_dir=None, gpu_ids=None, cpu_offload=False):
        self.model_dir = model_dir or os.path.join(MODEL_DIR, "SoulX-FlashTalk-14B")
        self.gpu_ids = gpu_ids or [0]
        self.cpu_offload = cpu_offload

    def generate(self, audio_path: str, output_path=None, mode="final") -> str:
        """
        Generate avatar video from audio file.

        Args:
            audio_path: Path to WAV audio (lip-sync driven)
            output_path: Optional output path
            mode: "final" = single video, "stream" = yield frames

        Returns:
            Path to output video
        """
        # Use subprocess to call the SoulX-FlashTalk inference script
        cmd = [
            "python", "inference_script.py",
            "--audio", audio_path,
            "--output", output_path,
            "--gpu-ids", ",".join(map(str, self.gpu_ids)),
        ]
        if self.cpu_offload:
            cmd.append("--cpu-offload")

        result = subprocess.run(cmd, capture_output=True, text=True, cwd=REPO_DIR)
        return result.stdout.strip()
```

### `openclaw_integration/soulx_hook.py` — OpenClaw Hook

Mirrors `javis_hook.py` exactly:

```python
class SoulXHook(JavisHook):
    """
    OpenClaw agent hook for SoulX digital human.
    Inherits from JavisHook's pattern; extends with avatar rendering.
    """

    def notify(self, message: str, priority="normal", async_mode=True):
        # TTS notification (inherit Javis behavior)
        super().notify(message, priority, async_mode)
        # NEW: render avatar in background
        if async_mode:
            def _render():
                self._pipeline.render(message, mode="final")
            threading.Thread(target=_render).start()
        else:
            self._pipeline.render(message, mode="final")
```

### `claude_hooks/soulx_speak.py` — Claude Code Hook

```python
# Mirrors javis_speak.py but calls SoulXAvatarPipeline instead of TTS only.
# On Stop event:
#   1. Extract last_assistant_message (same as Javis)
#   2. Truncate to MAX_CHARS
#   3. Call pipeline.render(text)
#   4. Optionally open video file with default viewer
```

---

## Integration Points (vs Javis-TTS-Plugin)

| Aspect | Javis-TTS-Plugin | SoulX-DigitalHuman-Plugin |
|---|---|---|
| Output | Audio (`.wav`) | Video (`.mp4`) + Audio |
| Trigger | `Stop` hook + Claude wrapper | Same (avatar video on stop) |
| OpenClaw skill | TTS playback hook | Avatar video generation hook |
| Engine abstraction | 4 TTS engines | 3 TTS engines + 1 Avatar engine |
| Blocking | Non-blocking TTS | Non-blocking TTS + Avatar render |
| GPU requirement | None (CPU TTS fine) | GPU recommended (SoulX needs 40-64GB VRAM) |
| Stream mode | Terminal output + audio | Real-time avatar frames during thinking |
| Claude wrapper | `javis_claude.py` | `soulx_claude.py` (same pattern) |
| Model download | Manual | `download_models.sh` (HuggingFace CLI) |

---

## Environment Variables

```bash
# SoulX Digital Human Plugin
SOULX_MODEL_DIR=~/.soulx/models
SOULX_GPU_IDS=0,1,2,3        # Comma-separated GPU IDs for multi-GPU
SOULX_CPU_OFFLOAD=1           # Enable if <64GB VRAM available
SOULX_MODE=final              # final | stream
SOULX_TTS_ENGINE=auto         # auto | minimax | melotts | edge
SOULX_MAX_CHARS=500
SOULX_SKIP_AVATAR=0           # Set to 1 to disable avatar (TTS only)
SOULX_PREVIEW=1               # Auto-open generated video

# TTS API keys (reuses same vars as Javis)
MINIMAX_API_KEY=...
```

---

## Installation

```bash
# Clone repo
git clone https://github.com/fuleinist/soulx-digitalhuman-plugin.git
cd soulx-digitalhuman-plugin

# Install dependencies
pip install -r requirements.txt

# Download models (requires ~80GB disk, HuggingFace login for SoulX)
bash models/download_models.sh

# Install OpenClaw skill
clawhub install yourhandle/soulx-digitalhuman

# Install Claude Code hook
python claude_hooks/install.py

# Or manual: symlink soulx_speak.py to ~/.claude/hooks/
ln -s "$(pwd)/claude_hooks/soulx_speak.py" ~/.claude/hooks/
```

---

## Key Design Decisions

### 1. Parallel TTS + Avatar (not sequential)
Avatar needs audio first (lip-sync). But we can run TTS generation and avatar pipeline in parallel — TTS produces audio, avatar consumes it. In stream mode, we start avatar render immediately when first audio chunk arrives.

### 2. CPU offload for single-GPU users
SoulX requires 64GB VRAM for single GPU. The `--cpu-offload` flag enables offloading to RAM for users with 40-48GB cards (RTX 4090). Trade-off: slightly higher latency but accessible hardware.

### 3. Fallback chain: SoulX → talking-head → static avatar
If SoulX GPU unavailable or fails, fall back to:
1. SoulX-FlashHead (lighter, real-time on RTX 4090/5090, no face model)
2. Static avatar image + TTS (Javis fallback)
3. TTS only (pure audio, no avatar)

### 4. Stream mode vs Final mode
- **Final mode** (default): Wait for Claude to finish → extract summary → render avatar once. Lowest latency concern, best quality.
- **Stream mode**: Kick off avatar as soon as first meaningful text arrives. Show incremental avatar updates. Risk: GPU queue buildup if Claude is verbose.

### 5. Multi-turn memory (same as Javis briefing pattern)
SoulX can do infinite streaming (per the paper). For multi-turn conversations, we maintain a short audio history buffer and feed it to SoulX so the avatar maintains consistency across turns.

---

## What's Needed to Build This

1. **Python wrapper** for SoulX-FlashTalk inference scripts (subprocess call or direct model loading)
2. **Audio-to-avatar pipeline** matching SoulX's input format (16kHz WAV expected by wav2vec2)
3. **OpenClaw skill manifest** (`skill.json`, `SKILL.md`) following the Javis pattern
4. **Claude Code hook** (`soulx_speak.py`) mirroring `javis_speak.py` but adding avatar rendering
5. **Claude wrapper** (`soulx_claude.py`) mirroring `javis_claude.py`
6. **Model download script** (`download_models.sh`) using `huggingface-cli`
7. **Fallback chain** implementation for non-GPU environments

---

## GitHub Topics / Keywords

`digital-human` `soulx` `flashtalk` `openclaw-plugin` `claude-code-hook` `real-time-avatar` `lip-sync` `audio-driven-avatar` `talking-head` `ai-agent`