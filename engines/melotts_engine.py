"""MeloTTS — offline multi-language TTS."""

import os
import uuid
import tempfile
import subprocess


class MeloTTSEngine:
    """MeloTTS — offline, no API key needed."""

    LANGUAGES = {
        "en": "EN-US",
        "zh": "ZH",
        "ja": "JA",
        "ko": "KO",
        "es": "ES",
        "fr": "FR",
    }

    def __init__(
        self,
        language: str = "en",
        speed: float = 1.0,
        output_dir: Optional[str] = None,
        **kwargs,
    ):
        self.lang_code = self.LANGUAGES.get(language, "EN-US")
        self.speed = speed
        self.output_dir = output_dir or tempfile.gettempdir()
        self._model = None

    @property
    def model(self):
        if self._model is None:
            from melo.api import TTS
            self._model = TTS(lang=self.lang_code)
        return self._model

    def speak(self, text: str, return_path: bool = False, **kwargs) -> str:
        """
        Synthesize speech.

        Args:
            text: Text to synthesize
            return_path: If True, return path; else play

        Returns:
            Path to audio file if return_path else ""
        """
        output_file = os.path.join(
            self.output_dir,
            f"melotts_{uuid.uuid4().hex[:8]}.wav",
        )

        self.model.tts_to_file(
            text=text,
            output_path=output_file,
            speed=self.speed,
        )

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