from pathlib import Path

import pytest

from keer.core.assistant import extract_wake_command
from keer.llm.ollama import Intent, OllamaBrain
from keer.tools.desktop import DesktopTools, ToolError


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Jarvis, open Chrome", (True, "open Chrome")),
        ("జార్విస్ క్రోమ్ ఓపెన్ చేయి", (True, "క్రోమ్ ఓపెన్ చేయి")),
        ("please open Chrome", (False, "please open Chrome")),
    ],
)
def test_wake_phrase_extraction(text: str, expected: tuple[bool, str]) -> None:
    assert extract_wake_command(text) == expected


def test_desktop_tool_rejects_unregistered_action() -> None:
    tools = DesktopTools(project_dir=Path("."))
    with pytest.raises(ToolError, match="outside KEER"):
        tools.execute(Intent("run_shell", "anything", "", "run it"))


def test_desktop_tool_rejects_unapproved_app() -> None:
    tools = DesktopTools(project_dir=Path("."))
    with pytest.raises(ToolError, match="outside KEER"):
        tools.execute(Intent("open_app", "powershell", "", "opening"))


@pytest.mark.parametrize("url", ["http://example.com", "https://user:pass@example.com", "not a url"])
def test_website_tool_rejects_unsafe_urls(url: str) -> None:
    with pytest.raises(ToolError, match="HTTPS"):
        DesktopTools.open_website(url)


@pytest.mark.parametrize(
    ("command", "language", "expected"),
    [
        ("open Notepad", "en", Intent("open_app", "notepad", "", "Opening notepad.")),
        ("open Downloads folder", "en", Intent("open_folder", "downloads", "", "Opening downloads.")),
        ("వాల్యూమ్ పెంచు", "te", Intent("volume", "up", "", "వాల్యూమ్ మార్చాను.")),
        ("దయచేసి యూట్యూబ్ తెరవండి", "te", Intent("open_website", "none", "https://www.youtube.com", "వెబ్‌సైట్ తెరుస్తున్నాను.")),
        ("scroll down", "en", Intent("scroll", "down", "", "Scrolling down.")),
    ],
)
def test_common_commands_resolve_without_llm(
    command: str, language: str, expected: Intent
) -> None:
    assert OllamaBrain().understand(command, language) == expected


def test_irrelevant_model_url_is_discarded_for_non_website_action() -> None:
    brain = OllamaBrain()
    brain._request = lambda *_args, **_kwargs: {
        "message": {
            "content": (
                '{"action":"open_app","target":"notepad",'
                '"url":"file:///C:/notepad","reply":"Opening Notepad."}'
            )
        }
    }
    intent = brain.understand("please launch the notes editor", "en")
    assert intent.action == "open_app"
    assert intent.url == ""


def test_transcriber_is_unloaded_before_fallback_llm_call() -> None:
    brain = OllamaBrain()
    calls: list[str] = []
    brain._request = lambda *_args, **_kwargs: {
        "message": {
            "content": (
                '{"action":"unsupported","target":"none","url":"",'
                '"reply":"I cannot do that yet."}'
            )
        }
    }
    intent = brain.understand("please summarize what is visible", "en", lambda: calls.append("released"))
    assert intent.action == "unsupported"
    assert calls == ["released"]
