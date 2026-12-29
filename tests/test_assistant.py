from keer.config import Settings
from keer.core.assistant import response_for


def test_english_response_echoes_recognized_text() -> None:
    assert response_for("open Chrome", "en") == "I heard: open Chrome"


def test_telugu_response_uses_telugu_text() -> None:
    assert response_for("క్రోమ్ ఓపెన్ చేయి", "te") == "మీరు ఇలా చెప్పారు: క్రోమ్ ఓపెన్ చేయి"


def test_unknown_language_uses_english_fallback() -> None:
    assert response_for("hello", None) == "I heard: hello"


def test_settings_reject_invalid_recording_duration() -> None:
    try:
        Settings(recording_seconds=61)
    except ValueError as exc:
        assert "between 0.25 and 60" in str(exc)
    else:
        raise AssertionError("invalid recording duration was accepted")
