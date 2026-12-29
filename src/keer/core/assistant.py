"""Phase 1 voice loop and safe local response behavior."""

from __future__ import annotations

import logging

from keer.audio.microphone import Microphone
from keer.audio.speech import Speaker
from keer.audio.transcription import Transcriber

logger = logging.getLogger(__name__)


def response_for(text: str, language: str | None) -> str:
    """Acknowledge recognized text without pretending Phase 2 is implemented."""
    if language == "te":
        return f"మీరు ఇలా చెప్పారు: {text}"
    return f"I heard: {text}"


class Assistant:
    def __init__(self, seconds: float = 5, model: str = "base") -> None:
        self.seconds = seconds
        self.microphone = Microphone()
        self.transcriber = Transcriber(model)
        self.speaker = Speaker()
        self._stopped = False

    def stop(self) -> None:
        self._stopped = True
        self.speaker.close()

    def run(self) -> None:
        print("KEER is listening in short, visible recordings. Say 'Jarvis stop' or press Ctrl+C to exit.")
        print("Press Enter to record each command; this avoids an always-on microphone.")
        try:
            while not self._stopped:
                command = input("\n[Mic ready; recording starts after Enter] [q] quit: ")
                if command.strip().casefold() == "q":
                    break
                if self._stopped:
                    break
                recording = self.microphone.record(self.seconds)
                transcript = self.transcriber.transcribe(recording.samples, recording.sample_rate)
                if not transcript.text:
                    print("I didn't catch that. Please try again.")
                    continue
                print(f"You ({transcript.language or 'unknown'}): {transcript.text}")
                if "stop" in transcript.text.casefold() and "jarvis" in transcript.text.casefold():
                    print("Stopping KEER.")
                    break
                reply = response_for(transcript.text, transcript.language)
                print(f"KEER: {reply}")
                self.speaker.speak(reply, transcript.language)
        except KeyboardInterrupt:
            print("\nStopping KEER.")
        finally:
            self.stop()
