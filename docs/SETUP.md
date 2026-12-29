# Setup and run (Windows)

Use Python 3.10 or 3.11. From the repository root in PowerShell:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\python -m pip install -e ".[dev]"
```

Whisper `base` is multilingual, CPU friendly, and about 150 MB. Download it
once explicitly while online:

```powershell
.\.venv\Scripts\keer --download-model base
```

Ollama should be running locally with `llama3.2:3b` already installed. Check it:

```powershell
.\.venv\Scripts\keer --check-ollama
```

Start hands-free voice commands. This flag is the explicit opt-in to keep the
microphone actively listening in short chunks:

```powershell
.\.venv\Scripts\keer --listen
```

Say “Jarvis” followed by one request, such as “Jarvis, open Notepad” or
“Jarvis, open YouTube.” Say “Jarvis stop” or press Ctrl+C to exit. KEER prints a
live-listening banner and does not save audio. The initial actions open Chrome,
VS Code, Notepad, Calculator, common folders, or an HTTPS website; volume and
page scrolling are supported too. Unsupported actions are declined.
Common, clear commands are handled immediately; less common phrasing is
interpreted by the local 3B model and may take longer on a CPU.

Use `--seconds 8` for longer listening chunks. Use `--list-microphones` to
inspect available devices. To use the original press-Enter recording mode,
start `keer` without `--listen`.

Whisper and Ollama operate locally. Opening a website itself requires internet.
English voice output uses a Windows SAPI voice. Telugu replies are printed as
text because a compatible offline Telugu voice is not installed.

Run checks:

```powershell
.\.venv\Scripts\python -m pytest
.\.venv\Scripts\ruff check .
```

If Windows microphone privacy settings block capture, enable microphone access
for desktop apps in Windows Settings → Privacy & security → Microphone.
