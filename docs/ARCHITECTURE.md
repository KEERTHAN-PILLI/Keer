# KEER Phase 1 architecture

`keer.__main__` provides a terminal entry point. `core.assistant` runs a visible,
push-to-record loop. `audio.microphone` captures finite 16 kHz mono float audio and
stops PortAudio on both success and failure. `audio.transcription` runs multilingual
faster-whisper on CPU with int8 computation and only uses locally cached weights.
`audio.speech` uses Windows SAPI through pyttsx3 for English and reports Telugu as
text-only because a compatible offline Telugu voice has not been verified.

No Phase 2 model orchestration, desktop control, wake-word listener, or GUI is in
this delivery. The Ollama installation is not required for Phase 1.
