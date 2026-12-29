"""Validated Phase 1 configuration defaults."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    model: str = "small"
    compute_type: str = "int8"
    sample_rate: int = 16_000
    recording_seconds: float = 5.0

    def __post_init__(self) -> None:
        if not self.model.strip():
            raise ValueError("Whisper model name cannot be empty.")
        if not 0.25 <= self.recording_seconds <= 60:
            raise ValueError("Recording length must be between 0.25 and 60 seconds.")
