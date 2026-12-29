# KEER voice-command architecture

`keer.__main__` opens `ui.app` by default. The Tk window starts a visible
repeated-chunk microphone loop and shows status, transcript, action, and reply
events. `--listen` starts the terminal listener; `--console` uses press-Enter
recording. `core.assistant` waits for an English or Telugu wake phrase,
then calls `llm.ollama` for one constrained JSON intent. `tools.desktop` checks
the action and every parameter against registered allowlists before using
Windows process launch, Explorer, the default browser, or media/navigation keys.
No model output is passed to a shell.

`audio.microphone` captures finite 16 kHz mono chunks and stops PortAudio after
each. `audio.transcription` runs multilingual faster-whisper `small` on CPU
with int8 computation and only uses locally cached weights. Ollama is called on
127.0.0.1 with `qwen3:4b`, a strict JSON schema, small context/output limits,
and unloads it after each request. Whisper is released before an LLM request
and reloaded for the next voice chunk to limit peak RAM use. English speech output uses
Windows SAPI through pyttsx3. Telugu output is text-only until a compatible
offline Telugu voice is verified.

Screen reading, browser DOM interaction, dictation, multi-action planning,
memory, and a desktop GUI remain future work. KEER performs at most one
allowlisted action for each wake phrase.
