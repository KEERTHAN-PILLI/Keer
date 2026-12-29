# Setup and run (Windows)

Use Python 3.10 or 3.11. In PowerShell from the repository root:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\python -m pip install -e ".[dev]"
```

The first setup downloads Python packages. Whisper weights are a separate,
explicit download. `base` is multilingual and is the recommended starting point
for this 8 GB CPU laptop; the first download is roughly 150 MB. It is cached by
faster-whisper in the user Hugging Face cache and is not part of the repository:

```powershell
.\.venv\Scripts\keer --download-model base
```

Start KEER:

```powershell
.\.venv\Scripts\keer
```

Press Enter to capture one five-second command. The microphone indicator is
printed before each recording. Press `q` then Enter or Ctrl+C to exit. Change
capture duration with `--seconds 8`. Select/list microphones with
`--list-microphones` (selection by index is not wired up in this phase). The
first launch needs no network if dependencies and Whisper weights are cached.

For a response-only check, without microphone access:

```powershell
.\.venv\Scripts\keer --text "hello"
.\.venv\Scripts\keer --text "నమస్కారం" --language te
```

English output uses an installed Windows SAPI voice. Telugu transcription and
response text are supported; offline Telugu speech output is not claimed.

Run checks:

```powershell
.\.venv\Scripts\python -m pytest
.\.venv\Scripts\ruff check .
```

If Windows microphone privacy settings block capture, enable microphone access
for desktop apps in Windows Settings → Privacy & security → Microphone.
