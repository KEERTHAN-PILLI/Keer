"""CLI and desktop entry point for KEER."""

from __future__ import annotations

import argparse
import io
import logging
import sys

from keer.audio.microphone import Microphone
from keer.audio.transcription import Transcriber
from keer.core.assistant import Assistant, response_for
from keer.llm.ollama import OllamaBrain, select_model


class _NullTextStream(io.TextIOBase):
    """Discard console text when the app is launched through pythonw.exe."""

    @property
    def encoding(self) -> str:
        return "utf-8"

    def write(self, text: str) -> int:
        return len(text)

    def flush(self) -> None:
        pass


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description="Local English and Telugu voice assistant")
    result.add_argument("--model", default="small", help="Cached multilingual Whisper model (default: small)")
    result.add_argument("--seconds", type=float, default=5, help="Duration of each recording, 0.25–60")
    result.add_argument("--listen", action="store_true", help="Enable visible continuous, wake-word listening")
    result.add_argument("--console", action="store_true", help="Use the earlier press-Enter console mode")
    result.add_argument(
        "--ollama-model",
        help="Override the selected local model (default: Qwen3 1.7B)",
    )
    result.add_argument(
        "--advanced-reasoning",
        action="store_true",
        help="Use the optional Qwen3 4B Instruct model instead of the primary model",
    )
    result.add_argument(
        "--model-keep-alive",
        help=(
            "Override Ollama residency (default: primary 10m; advanced unloads after each request). "
            "Use 0 to unload immediately."
        ),
    )
    result.add_argument("--check-ollama", action="store_true", help="Check local Ollama and selected model")
    result.add_argument("--download-model", metavar="SIZE", help="Explicitly download/cache a Whisper model")
    result.add_argument("--list-microphones", action="store_true", help="List available recording devices")
    result.add_argument("--text", metavar="TEXT", help="Print a sample response without recording")
    result.add_argument("--language", choices=("en", "te"), default="en", help="Language for --text")
    result.add_argument("--verbose", action="store_true", help="Show diagnostic logs")
    return result


def main() -> int:
    if sys.stdout is None:
        sys.stdout = _NullTextStream()
    if sys.stderr is None:
        sys.stderr = _NullTextStream()
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = parser().parse_args()
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    try:
        ollama_model = select_model(args.advanced_reasoning, args.ollama_model)
        if args.download_model:
            print(f"Downloading multilingual Whisper '{args.download_model}' to the local model cache…")
            path = Transcriber.download(args.download_model)
            print(f"Model cached. Cache location: {path}")
            return 0
        if args.list_microphones:
            for index, device in enumerate(Microphone.list_devices()):
                if int(device.get("max_input_channels", 0)) > 0:
                    print(f"{index}: {device['name']} ({device['max_input_channels']} input channels)")
            return 0
        if args.text is not None:
            print(response_for(args.text, args.language))
            return 0
        if args.check_ollama:
            brain = OllamaBrain(ollama_model, keep_alive=args.model_keep_alive)
            brain.check_model()
            print(f"Ollama is ready with {ollama_model}.")
            return 0
        if args.listen:
            assistant = Assistant(
                seconds=args.seconds,
                model=args.model,
                ollama_model=ollama_model,
                ollama_keep_alive=args.model_keep_alive,
            )
            assistant.run_listen()
        elif args.console:
            assistant = Assistant(
                seconds=args.seconds,
                model=args.model,
                ollama_model=ollama_model,
                ollama_keep_alive=args.model_keep_alive,
            )
            assistant.run()
        else:
            from keer.ui.app import run_gui

            run_gui(ollama_model=ollama_model, ollama_keep_alive=args.model_keep_alive)
        return 0
    except (RuntimeError, ValueError, OSError) as exc:
        print(f"KEER: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
