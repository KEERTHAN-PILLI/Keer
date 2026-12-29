"""Finite microphone capture with guaranteed stream cleanup."""

from __future__ import annotations

import logging
from dataclasses import dataclass

import numpy as np
import sounddevice as sd

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Recording:
    samples: np.ndarray
    sample_rate: int


class Microphone:
    def __init__(self, sample_rate: int = 16_000, device: int | str | None = None) -> None:
        self.sample_rate = sample_rate
        self.device = device

    @staticmethod
    def list_devices() -> list[dict[str, object]]:
        return [dict(item) for item in sd.query_devices()]

    @staticmethod
    def stop() -> None:
        """Interrupt and release an active recording stream if one exists."""
        sd.stop()

    def record(self, seconds: float) -> Recording:
        if not 0.25 <= seconds <= 60:
            raise ValueError("Recording length must be between 0.25 and 60 seconds.")
        try:
            device_info = sd.query_devices(self.device, "input")
            channels = min(1, int(device_info["max_input_channels"]))
            if channels < 1:
                raise RuntimeError("The selected microphone has no input channels.")
            logger.info("Recording %.1f seconds from %s", seconds, device_info["name"])
            samples = sd.rec(
                int(seconds * self.sample_rate),
                samplerate=self.sample_rate,
                channels=channels,
                dtype="float32",
                device=self.device,
            )
            sd.wait()
            return Recording(samples.reshape(-1), self.sample_rate)
        except (sd.PortAudioError, OSError) as exc:
            sd.stop()
            raise RuntimeError(f"Microphone recording failed: {exc}") from exc
        finally:
            # stop() is safe after wait and also releases a stream interrupted by an error.
            sd.stop()
