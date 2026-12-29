"""Offline multilingual transcription using faster-whisper."""

from __future__ import annotations

import gc
import logging
from dataclasses import dataclass
from pathlib import Path

from faster_whisper import WhisperModel

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Transcript:
    text: str
    language: str | None
    language_probability: float | None


class Transcriber:
    def __init__(self, model_size: str = "small", compute_type: str = "int8") -> None:
        self.model_size = model_size
        self.compute_type = compute_type
        self._model: WhisperModel | None = None

    def unload(self) -> None:
        """Release Whisper memory before loading an Ollama model on low-RAM PCs."""
        self._model = None
        gc.collect()

    def _load(self) -> WhisperModel:
        if self._model is None:
            try:
                self._model = WhisperModel(
                    self.model_size,
                    device="cpu",
                    compute_type=self.compute_type,
                    local_files_only=True,
                )
            except (OSError, RuntimeError) as exc:
                raise RuntimeError(
                    f"Whisper model '{self.model_size}' is not cached. Run "
                    f"`keer --download-model {self.model_size}` once while online."
                ) from exc
        return self._model

    @staticmethod
    def download(model_size: str) -> Path:
        """Explicitly download/cache a multilingual Whisper model."""
        model = WhisperModel(model_size, device="cpu", compute_type="int8")
        # faster-whisper resolves downloaded snapshots into its Hugging Face cache.
        path = Path(str(model.model_path)) if hasattr(model, "model_path") else Path("~/.cache/huggingface/hub").expanduser()
        return path

    def transcribe(self, samples, sample_rate: int) -> Transcript:
        import numpy as np

        audio = np.asarray(samples, dtype=np.float32).reshape(-1)
        if audio.size == 0:
            raise ValueError("No audio samples were provided.")
        if sample_rate != 16_000:
            raise ValueError("Audio must be resampled to 16 kHz before transcription.")
        segments, info = self._load().transcribe(
            audio,
            beam_size=1,
            vad_filter=True,
            condition_on_previous_text=False,
        )
        text = " ".join(segment.text.strip() for segment in segments).strip()
        logger.info("Detected language %s (%.0f%%)", info.language, info.language_probability * 100)
        return Transcript(text, info.language, info.language_probability)
