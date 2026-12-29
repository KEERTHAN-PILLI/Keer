# Setup and run (Windows)

Use Python 3.10 or 3.11. From the repository root in PowerShell:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\python -m pip install -e ".[dev]"
```

KEER uses the multilingual Whisper `small` model by default (244 million
parameters, approximately 500 MB on disk). Download it once explicitly while
online:

```powershell
.\.venv\Scripts\keer --download-model small
```

The default local command model is Qwen3 4B (about 2.5 GB). Install it with
Ollama; your existing Ollama installation supports it:

```powershell
ollama pull qwen3:4b
```

The current Qwen2.5 Coder 3B remains installed for separate coding use. Verify
KEER's configured model:

```powershell
.\.venv\Scripts\keer --check-ollama
```

Start KEER. The desktop window opens and begins visible listening automatically
when you run it. Use `keer-desktop` to open the window without a terminal.

```powershell
.\.venv\Scripts\keer-desktop
```

The window has a red microphone-on indicator while capturing, displays each
transcript, and logs completed actions and responses. Click **Stop microphone**
to pause or close the window to exit. Say “Jarvis” followed by one request, such as “Jarvis, open Notepad” or
“Jarvis, open YouTube.” Say “Jarvis stop” or press Ctrl+C to exit. Audio is
processed in memory and not saved. Change recording chunk duration with
`--seconds 8`. To use the earlier press-Enter mode, run `keer --console`. The
terminal-only continuous listener is `keer --listen`.

Supported initial actions: open Chrome, VS Code, Notepad, Calculator, common
folders, or an HTTPS website; change volume; scroll the active page. Unsupported
actions are declined. English speech output uses Windows SAPI. Telugu replies
are printed as text because a compatible offline Telugu voice is not installed.

Normal recognition and command understanding are local. Opening websites
requires internet. Run checks with:

```powershell
.\.venv\Scripts\python -m pytest
.\.venv\Scripts\ruff check .
```

If Windows microphone privacy settings block capture, enable microphone access
for desktop apps in Windows Settings → Privacy & security → Microphone.
