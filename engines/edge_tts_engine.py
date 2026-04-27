"""Microsoft Edge TTS — free, no API key."""

import os
import uuid
import tempfile
import asyncio
import subprocess


class EdgeTTSEngine:
    """Microsoft Edge TTS — free, no API key, good quality."""

    VOICES = {
        "en": "en-US-AriaNeural",
        "zh": "zh-CN-XiaoxiaoNeural",
        "ja": "ja-JP-NanamiNeural",
        "ko": "ko-KR-SunHiNeural",
        "es": "es-ES-ElviraNeural",
        "fr": "fr-FR-DeniseNeural",
    }

    def __init__(
        self,
        language: str = "en",
        voice: Optional[str] = None,
        output_dir: Optional[str] = None,
        **kwargs,
    ):
        self.voice = voice or self.VOICES.get(language, self.VOICES["en"])
        self.output_dir = output_dir or tempfile.gettempdir()

    def speak(self, text: str, return_path: bool = False, **kwargs) -> str:
        """Synthesize speech via edge-tts subprocess."""
        output_file = os.path.join(
            self.output_dir,
            f"edge_{uuid.uuid4().hex[:8]}.mp3",
        )

        try:
            subprocess.run(
                [
                    "edge-tts",
                    "--voice", self.voice,
                    "--text", text,
                    "--output-file", output_file,
                ],
                check=True,
                capture_output=True,
            )
        except FileNotFoundError:
            raise RuntimeError(
                "edge-tts not found. Install: pip install edge-tts"
            )
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"edge-tts failed: {e.stderr.decode()}")

        # Convert mp3 to wav for SoulX compat
        wav_file = output_file.replace(".mp3", ".wav")
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-i", output_file, wav_file],
                check=True,
                capture_output=True,
            )
            os.remove(output_file)
            output_file = wav_file
        except (FileNotFoundError, subprocess.CalledProcessError):
            pass  # Keep mp3 if ffmpeg unavailable

        if return_path:
            return output_file
        else:
            self._play(output_file)
            return ""

    def _play(self, path: str):
        try:
            if os.name == "nt":
                import winsound
                winsound.PlaySound(path, winsound.SND_FILENAME)
            else:
                subprocess.Popen(["aplay", path], stderr=subprocess.DEVNULL)
        except Exception:
            pass


from typing import Optional