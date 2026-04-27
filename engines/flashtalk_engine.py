"""SoulX-FlashTalk avatar generation engine."""

import os
import subprocess
from typing import Optional

REPO_DIR = os.environ.get(
    "SOULX_REPO",
    os.path.join(os.path.dirname(__file__), "../../SoulX-FlashTalk"),
)
DEFAULT_MODEL_DIR = os.environ.get("SOULX_MODEL_DIR", os.path.join(os.path.dirname(__file__), "../models"))


class SoulXFlashTalkEngine:
    """
    Python wrapper for SoulX-FlashTalk inference.

    Supports:
    - Single GPU (64GB VRAM) with optional CPU offload
    - Multi-GPU (8xH800) for real-time 32 FPS
    - Streaming mode with frame yield
    """

    def __init__(
        self,
        model_dir: Optional[str] = None,
        gpu_ids: Optional[list[int]] = None,
        cpu_offload: bool = False,
        repo_dir: Optional[str] = None,
        inference_script: str = "inference.py",
        **kwargs,
    ):
        self.model_dir = model_dir or os.path.join(DEFAULT_MODEL_DIR, "SoulX-FlashTalk-14B")
        self.gpu_ids = gpu_ids or [int(os.environ.get("SOULX_GPU_ID", 0))]
        self.cpu_offload = cpu_offload or os.environ.get("SOULX_CPU_OFFLOAD") == "1"
        self.repo_dir = repo_dir or REPO_DIR
        self.inference_script = inference_script

    def generate(
        self,
        audio_path: str,
        output_path: Optional[str] = None,
        mode: str = "final",
    ) -> str:
        """
        Generate avatar video from audio file.

        Args:
            audio_path: Path to WAV audio (lip-sync driven)
            output_path: Optional output path
            mode: "final" = single video, "stream" = yield frames

        Returns:
            Path to output video
        """
        if not os.path.isabs(audio_path):
            audio_path = os.path.abspath(audio_path)

        script_path = os.path.join(self.repo_dir, self.inference_script)
        if not os.path.exists(script_path):
            raise FileNotFoundError(
                f"SoulX inference script not found: {script_path}\n"
                "Run: bash models/download_models.sh"
            )

        gpu_str = ",".join(str(g) for g in self.gpu_ids)

        cmd = [
            "python", script_path,
            "--audio", audio_path,
            "--gpu-ids", gpu_str,
        ]
        if self.cpu_offload:
            cmd.append("--cpu-offload")
        if mode == "stream":
            cmd.extend(["--stream", "--output", output_path or ""])

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=self.repo_dir,
        )

        if result.returncode != 0:
            raise RuntimeError(f"SoulX generation failed: {result.stderr}")

        # Parse output path from stdout or fall back
        out = result.stdout.strip()
        if out:
            return out
        if output_path and os.path.exists(output_path):
            return output_path

        # Find most recent output
        return self._latest_output()

    def _latest_output(self) -> str:
        """Find the most recent avatar output file."""
        output_dir = os.path.join(self.model_dir, "outputs")
        if os.path.isdir(output_dir):
            files = [
                os.path.join(output_dir, f)
                for f in os.listdir(output_dir)
                if f.endswith((".mp4", ".avi"))
            ]
            if files:
                return max(files, key=os.path.getmtime)
        return ""

    def is_available(self) -> bool:
        """Check if SoulX GPU environment is accessible."""
        try:
            result = subprocess.run(
                ["nvidia-smi", "-L"],
                capture_output=True,
                text=True,
            )
            return result.returncode == 0
        except FileNotFoundError:
            return False