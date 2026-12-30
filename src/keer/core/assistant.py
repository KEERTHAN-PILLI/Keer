"""Visible voice loops and safe local command orchestration."""

from __future__ import annotations

import logging
import re
from collections.abc import Callable

from keer.audio.microphone import Microphone
from keer.audio.speech import Speaker
from keer.audio.transcription import Transcriber
from keer.llm.ollama import PRIMARY_MODEL, OllamaBrain, OllamaError
from keer.tools.desktop import DesktopTools, ToolError

logger = logging.getLogger(__name__)


def response_for(text: str, language: str | None) -> str:
    """Simple response helper used by the Phase 1 text demo."""
    if language == "te":
        return f"మీరు ఇలా చెప్పారు: {text}"
    return f"I heard: {text}"


def extract_wake_command(text: str) -> tuple[bool, str]:
    """Return whether a Jarvis wake phrase occurred and the remaining request."""
    pattern = re.compile(r"\bjarvis\b|జార్విస్", re.IGNORECASE)
    match = pattern.search(text)
    if match is None:
        return False, text.strip()
    command = (text[: match.start()] + " " + text[match.end() :]).strip(" ,.!?\t\r\n")
    return True, command


class Assistant:
    def __init__(
        self,
        seconds: float = 5,
        model: str = "small",
        ollama_model: str = PRIMARY_MODEL,
        on_event: Callable[[str, str], None] | None = None,
        ollama_keep_alive: str | int | None = None,
    ) -> None:
        self.seconds = seconds
        self.microphone = Microphone()
        self.transcriber = Transcriber(model)
        self.speaker = Speaker()
        self.brain = OllamaBrain(ollama_model, keep_alive=ollama_keep_alive)
        self.tools = DesktopTools()
        self.on_event = on_event
        self._stopped = False

    def _notify(self, event: str, message: str = "") -> None:
        if self.on_event is not None:
            self.on_event(event, message)

    def stop(self) -> None:
        self._stopped = True
        self.microphone.stop()

    def run(self) -> None:
        print("KEER manual mode. Say 'Jarvis stop' or press Ctrl+C to exit.")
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
            self.speaker.close()

    def _handle_command(self, text: str, language: str | None) -> bool:
        """Handle one wake-qualified command. Return False for the voice stop command."""
        if re.search(r"\bstop\b|ఆపు|ఆపేయి", text, re.IGNORECASE):
            print("KEER stopped listening.")
            return False
        if not text:
            self.speaker.speak("Yes?", language)
            return True
        try:
            self._notify("processing", "Understanding your request locally…")
            intent = self.brain.understand(text, language, before_llm=self.transcriber.unload)
            if self._stopped:
                return False
            if intent.action == "unsupported":
                reply = intent.reply
            else:
                result = self.tools.execute(intent)
                self._notify("action", result)
                reply = intent.reply or result
        except (OllamaError, ToolError) as exc:
            logger.warning("Command was not completed: %s", exc)
            reply = f"I couldn't complete that: {exc}" if language != "te" else f"చేయలేకపోయాను: {exc}"
            self._notify("error", str(exc))
        print(f"KEER: {reply}")
        self._notify("response", reply)
        self.speaker.speak(reply, language)
        return True

    def run_listen(self) -> None:
        """Continuously process short in-memory chunks after explicit microphone opt-in."""
        try:
            self._notify("starting", "Checking the local command model…")
            self.brain.check_model()
            self.brain.prepare_model()
            print("=" * 64)
            print("LIVE LISTENING: microphone is active in repeated short chunks.")
            print("Say 'Jarvis' followed by a request. Say 'Jarvis stop' or press Ctrl+C to exit.")
            print("Audio is processed locally in memory and is not saved to disk.")
            print("=" * 64)
            self._notify("ready", "Local models ready. Listening for Jarvis.")
            armed = False
            while not self._stopped:
                self._notify("listening", "Mic on — say Jarvis followed by a command.")
                recording = self.microphone.record(self.seconds)
                self._notify("processing", "Transcribing locally…")
                transcript = self.transcriber.transcribe(recording.samples, recording.sample_rate)
                if not transcript.text:
                    continue
                print(f"Heard ({transcript.language or 'unknown'}): {transcript.text}")
                self._notify("transcript", f"You ({transcript.language or 'unknown'}): {transcript.text}")
                woke, command = extract_wake_command(transcript.text)
                if woke:
                    armed = True
                    if not command:
                        continue
                if not armed:
                    continue
                # Permit the wake word and request to land in adjacent recording chunks.
                if command:
                    armed = False
                keep_listening = self._handle_command(command, transcript.language)
                if not keep_listening:
                    break
        except KeyboardInterrupt:
            print("\nStopping KEER.")
        except (OllamaError, RuntimeError, OSError, ValueError) as exc:
            if not self._stopped:
                self._notify("error", str(exc))
        finally:
            self.stop()
            self.speaker.close()
            self._notify("stopped", "Microphone stopped.")
