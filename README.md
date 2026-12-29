# KEER — JARVIS Personal AI Desktop Agent

KEER is a local-first Windows voice assistant. **Phase 1** provides finite
microphone recording, multilingual English/Telugu transcription with
faster-whisper, audible English replies, and readable Telugu replies. It does
not yet execute desktop commands; that belongs to a later phase.

## Quick start

See [docs/SETUP.md](docs/SETUP.md) for Python environment setup, the explicit
Whisper model download, run commands, and verification steps.

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
.\.venv\Scripts\keer --download-model base
.\.venv\Scripts\keer
```

Whisper weights are not downloaded implicitly. The application records only
after Enter is pressed and shows each recording window in the terminal. Use
Ctrl+C to stop at any time.

## Project map

- `src/keer/audio/`: microphone, transcription, speech output
- `src/keer/core/`: assistant loop and response behavior
- `src/keer/config/`: validated defaults
- `tests/`: unit tests
- `docs/`: setup and architecture

## Privacy

Audio is processed in memory and is not written to disk. Whisper runs locally.
No API key is needed. Local caches, recordings, screenshots, databases, and
secrets are excluded by `.gitignore`.
