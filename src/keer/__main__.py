"""CLI entry point for KEER Phase 1."""

from __future__ import annotations

import argparse
import logging
import sys

from keer.audio.microphone import Microphone
from keer.audio.transcription import Transcriber
from keer.core.assistant import Assistant, response_for


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description="Local English and Telugu voice assistant")
    result.add_argument("--model", default="base", help="Cached faster-whisper model (default: base)")
    result.add_argument("--seconds", type=float, default=5, help="Duration of each recording, 0.25–60")
    result.add_argument("--download-model", metavar="SIZE", help="Explicitly download/cache a Whisper model")
    result.add_argument("--list-microphones", action="store_true", help="List available recording devices")
    result.add_argument("--text", metavar="TEXT", help="Print a sample response without recording")
    result.add_argument("--language", choices=("en", "te"), default="en", help="Language for --text")
    result.add_argument("--verbose", action="store_true", help="Show diagnostic logs")
    return result


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = parser().parse_args()
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    try:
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
        Assistant(seconds=args.seconds, model=args.model).run()
        return 0
    except (RuntimeError, ValueError, OSError) as exc:
        print(f"KEER: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
