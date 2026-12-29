# KEER project guidance

- Keep the application local-first and compatible with Windows and Python 3.10+.
- Do not add paid services, API keys, silent model downloads, or arbitrary shell execution.
- Keep microphone capture finite and release audio resources after each recording.
- Keep Telugu voice synthesis explicitly marked unavailable unless a tested offline Telugu voice is installed.
- Never commit audio, screenshots, model weights, virtual environments, local databases, or secrets.
- Run `python -m pytest` and `ruff check .` after code changes.
- Keep voice actions registered and parameter-validated; never execute generated shell text.
- Keep microphone listening visible; the normal GUI launch is the user's explicit start action and must include an immediate Stop control.
