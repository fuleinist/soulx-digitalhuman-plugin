"""MiniMax Speech 2.8 HD TTS engine."""

import os
import uuid
import tempfile
import subprocess
import urllib.request
import urllib.parse

DEFAULT_API_URL = "https://api.minimax.chat/v1/t2a_v2"


class MiniMaxEngine:
    """MiniMax Speech 2.8 HD — high-quality cloud TTS."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        voice_id: str = "female_shaonan",
        output_dir: Optional[str] = None,
        **kwargs,
    ):
        self.api_key = api_key or os.environ.get("MINIMAX_API_KEY", "")
        self.voice_id = voice_id
        self.output_dir = output_dir or tempfile.gettempdir()

        if not self.api_key:
            raise RuntimeError(
                "MINIMAX_API_KEY not set. "
                "Get a key at https://platform.minimax.chat/"
            )

    def speak(self, text: str, return_path: bool = False) -> str:
        """
        Generate speech from text.

        Args:
            text: Text to synthesize
            return_path: If True, return path to audio file; else play immediately

        Returns:
            Path to audio file (or empty string if streaming)
        """
        output_file = os.path.join(
            self.output_dir,
            f"minimax_{uuid.uuid4().hex[:8]}.wav",
        )

        payload = {
            "model": "speech-02-hd",
            "text": text,
            "voice_setting": {
                "voice_id": self.voice_id,
                "speed": 1.0,
                "vol": 1.0,
                "pitch": 0,
            },
            "audio_setting": {
                "sample_rate": 16000,
                "bitrate": 128000,
                "format": "wav",
            },
        }

        data = bytes(urllib.parse.urlencode(payload).encode())
        req = urllib.request.Request(
            DEFAULT_API_URL,
            data=data,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            method="POST",
        )

        with urllib.request.urlopen(req, timeout=60) as resp:
            audio_data = resp.read()

        with open(output_file, "wb") as f:
            f.write(audio_data)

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


# Re-enable Optional import that registry uses
from typing import Optional