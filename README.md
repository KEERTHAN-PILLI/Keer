# KEER — JARVIS Personal AI Desktop Agent

KEER is a local-first Windows voice assistant. It supports English/Telugu
transcription, English speech output, Telugu text replies, and safe voice
commands through a locally installed Ollama model.

## Quick start

See [docs/SETUP.md](docs/SETUP.md) for setup and verification.

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
.\.venv\Scripts\keer --download-model base
.\.venv\Scripts\keer --listen
```

Whisper weights are not downloaded implicitly. `--listen` opts into visible
continuous microphone listening. Say “Jarvis” followed by one request, or
“Jarvis stop” to exit. Ctrl+C also stops listening. Audio is handled in memory
and not written to disk.

Only wake-qualified speech is sent to local Ollama `llama3.2:3b`. The action
allowlist can open Chrome, VS Code, Notepad, Calculator, Downloads, Documents,
Desktop, the KEER project, and HTTPS websites. It also supports volume and page
scrolling. Model output must pass strict JSON parsing and argument validation.
Arbitrary shell execution is not available.

## Project map

- `src/keer/audio/`: microphone, transcription, speech output
- `src/keer/core/`: assistant loop, wake phrase, command orchestration
- `src/keer/llm/`: local Ollama structured intent parsing
- `src/keer/tools/`: validated desktop action registry
- `src/keer/config/`: validated defaults
- `tests/`: unit tests
- `docs/`: setup and architecture

## Privacy

Whisper and Ollama run locally. No API key is needed. Local caches, recordings,
screenshots, databases, and secrets are excluded by `.gitignore`. Opening a
website requires internet access; the assistant and speech recognition do not.
