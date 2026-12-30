# KEER — JARVIS Personal AI Desktop Agent

KEER is a local-first Windows voice assistant. It supports English/Telugu
transcription, English speech output, Telugu text replies, and safe voice
commands through locally installed open models.

## Quick start

See [docs/SETUP.md](docs/SETUP.md) for setup and verification.

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
.\.venv\Scripts\keer --download-model small
ollama pull qwen3:1.7b
# Optional advanced reasoning model:
ollama pull qwen3:4b-instruct
.\.venv\Scripts\keer-desktop
```

The default voice stack is multilingual Whisper small (244M parameters) and
Qwen3 1.7B for command understanding. Ollama keeps the primary model warm for
10 minutes after use and releases the 4B Instruct model after each request by
default to limit RAM use. Select Qwen3 4B Instruct when advanced reasoning is
needed with `keer --advanced-reasoning` (or pass it to `keer-desktop`). KEER
generates brief status replies locally rather than spending model tokens on
them. The
existing Qwen2.5 Coder 3B remains available for coding-oriented tasks. Whisper
and Ollama weights stay local; no API keys are needed.

Running `keer-desktop` opens the desktop window without a terminal and starts visible microphone listening. Running `keer` opens the same window from the terminal.
The window shows a red live microphone indicator, the latest transcript,
completed actions, and replies. Use its Stop microphone button to pause. Say “Jarvis”
followed by one request, or “Jarvis stop” to exit. Ctrl+C also stops it. Audio
is handled in memory and not written to disk.

The action allowlist can open Chrome, VS Code, Notepad, Calculator, Downloads,
Documents, Desktop, the KEER project, and HTTPS websites. It also supports
volume and page scrolling. Model output must pass JSON parsing and argument
validation. Arbitrary shell execution is not available.

## Project map

- `src/keer/audio/`: microphone, transcription, speech output
- `src/keer/core/`: assistant loop, wake phrase, command orchestration
- `src/keer/llm/`: local Ollama structured intent parsing
- `src/keer/tools/`: validated desktop action registry
- `src/keer/config/`: validated defaults
- `tests/`: unit tests
- `docs/`: setup and architecture

## Privacy

Whisper and Ollama run locally. Local caches, recordings, screenshots,
databases, and secrets are excluded by `.gitignore`. Opening websites requires
internet access; recognition and command interpretation do not.
