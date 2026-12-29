"""Speech output with an honest Telugu text fallback."""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


class Speaker:
    def __init__(self) -> None:
        self._engine = None

    def speak(self, text: str, language: str | None) -> bool:
        """Speak English using Windows SAPI; return False for text-only fallback."""
        if language not in (None, "en"):
            print("[Telugu voice unavailable; showing text response instead.]", flush=True)
            return False
        try:
            if self._engine is None:
                import pyttsx3

                self._engine = pyttsx3.init()
            self._engine.say(text)
            self._engine.runAndWait()
            return True
        except (RuntimeError, OSError, ImportError) as exc:
            logger.warning("English speech output unavailable: %s", exc)
            print("[English speech unavailable; showing text response instead.]", flush=True)
            return False

    def close(self) -> None:
        if self._engine is not None:
            try:
                self._engine.stop()
            finally:
                self._engine = None
