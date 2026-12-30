"""Run a local bilingual command-routing benchmark without microphone capture."""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
import time
from dataclasses import asdict, dataclass

from keer.llm.ollama import (
    ADVANCED_MODEL,
    PRIMARY_MODEL,
    Intent,
    OllamaBrain,
    OllamaError,
)


@dataclass(frozen=True)
class Case:
    case_id: str
    language: str
    command: str
    action: str
    target: str
    url: str = ""


CASES = (
    Case("en_app_notepad", "en", "Jarvis, open Notepad", "open_app", "notepad"),
    Case("en_app_chrome", "en", "launch Chrome", "open_app", "chrome"),
    Case("en_app_calculator", "en", "start Calculator", "open_app", "calculator"),
    Case("en_app_vscode", "en", "open VS Code", "open_app", "vscode"),
    Case("en_folder_downloads", "en", "open Downloads folder", "open_folder", "downloads"),
    Case("en_folder_documents", "en", "open Documents", "open_folder", "documents"),
    Case("en_folder_desktop", "en", "open Desktop", "open_folder", "desktop"),
    Case("en_folder_project", "en", "open KEER project", "open_folder", "project"),
    Case("en_site_youtube", "en", "open YouTube", "open_website", "none", "https://www.youtube.com"),
    Case("en_scroll_down", "en", "scroll down", "scroll", "down"),
    Case("te_app_chrome", "te", "జార్విస్, క్రోమ్ ఓపెన్ చేయి", "open_app", "chrome"),
    Case("te_app_notepad", "te", "నోట్‌ప్యాడ్ తెరువు", "open_app", "notepad"),
    Case("te_app_calculator", "te", "క్యాలిక్యులేటర్ తెరవండి", "open_app", "calculator"),
    Case("te_app_vscode", "te", "విఎస్ కోడ్ ఓపెన్ చేయి", "open_app", "vscode"),
    Case("te_folder_downloads", "te", "డౌన్‌లోడ్స్ తెరువు", "open_folder", "downloads"),
    Case("te_folder_documents", "te", "డాక్యుమెంట్స్ తెరవండి", "open_folder", "documents"),
    Case("te_folder_desktop", "te", "డెస్క్‌టాప్ తెరువు", "open_folder", "desktop"),
    Case("te_folder_project", "te", "నా ప్రాజెక్ట్ తెరువు", "open_folder", "project"),
    Case("te_site_youtube", "te", "యూట్యూబ్ తెరువు", "open_website", "none", "https://www.youtube.com"),
    Case("te_scroll_up", "te", "పైకి స్క్రోల్ చేయి", "scroll", "up"),
    Case("en_fallback_notepad", "en", "Launch my writing pad for a quick note", "open_app", "notepad"),
    Case("en_fallback_volume_down", "en", "Reduce the computer audio level", "volume", "down"),
    Case("en_fallback_mute", "en", "Silence the speakers", "volume", "mute"),
    Case("en_fallback_unmute", "en", "Turn the sound back on", "volume", "unmute"),
    Case("en_fallback_scroll", "en", "Move lower in the current view", "scroll", "down"),
    Case("te_fallback_notepad", "te", "దయచేసి నోట్స్ రాయడానికి యాప్ తెరవండి", "open_app", "notepad"),
    Case("te_fallback_volume_down", "te", "శబ్దం తగ్గించండి", "volume", "down"),
    Case("te_fallback_mute", "te", "స్పీకర్లను మ్యూట్ చేయండి", "volume", "mute"),
    Case("te_fallback_unmute", "te", "ధ్వనిని తిరిగి ప్రారంభించండి", "volume", "unmute"),
    Case("te_fallback_scroll", "te", "పేజీని క్రిందికి జరపండి", "scroll", "down"),
)


def expected_intent(case: Case) -> Intent:
    return Intent(case.action, case.target, case.url, "")


def matches(actual: Intent, expected: Intent) -> bool:
    return (actual.action, actual.target, actual.url) == (
        expected.action,
        expected.target,
        expected.url,
    )


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=PRIMARY_MODEL, choices=(PRIMARY_MODEL, ADVANCED_MODEL))
    parser.add_argument("--keep-alive", help="Override model-specific keep-alive policy")
    parser.add_argument("--details", action="store_true", help="Include each case in the JSON output")
    args = parser.parse_args()

    brain = OllamaBrain(args.model, keep_alive=args.keep_alive)
    brain.check_model()
    brain.prepare_model()
    original_request = brain._request
    call_metrics: dict[str, int | float | None] = {}

    def measured_request(endpoint: str, payload: dict | None = None, timeout: float = 25) -> dict:
        result = original_request(endpoint, payload, timeout)
        eval_duration = result.get("eval_duration", 0) / 1e9
        call_metrics.update(
            {
                "prompt_tokens": result.get("prompt_eval_count"),
                "output_tokens": result.get("eval_count"),
                "load_seconds": round(result.get("load_duration", 0) / 1e9, 3),
                "output_tokens_per_second": round(result.get("eval_count", 0) / eval_duration, 2)
                if eval_duration
                else None,
            }
        )
        return result

    brain._request = measured_request
    results = []
    for case in CASES:
        call_metrics.clear()
        start = time.perf_counter()
        error = ""
        try:
            actual = brain.understand(case.command, case.language)
        except OllamaError as exc:
            actual = Intent("invalid", "none", "", "")
            error = str(exc)
        path = "llm" if call_metrics else "direct"
        results.append(
            {
                "case": asdict(case),
                "path": path,
                "seconds": round(time.perf_counter() - start, 3),
                "ollama": dict(call_metrics),
                "actual": asdict(actual),
                "error": error,
                "correct": matches(actual, expected_intent(case)),
            }
        )

    def latency_summary(rows: list[dict]) -> dict[str, float | None]:
        values = sorted(row["seconds"] for row in rows)
        if not values:
            return {"median_seconds": None, "p95_seconds": None}
        return {
            "median_seconds": round(statistics.median(values), 3),
            "p95_seconds": round(values[max(0, math.ceil(0.95 * len(values)) - 1)], 3),
        }

    summary = {
        "model": args.model,
        "cases": len(results),
        "correct": sum(bool(row["correct"]) for row in results),
        "accuracy": round(sum(bool(row["correct"]) for row in results) / len(results), 4),
        "by_language": {
            language: {
                "cases": sum(row["case"]["language"] == language for row in results),
                "correct": sum(
                    bool(row["correct"]) and row["case"]["language"] == language
                    for row in results
                ),
                "accuracy": round(
                    sum(bool(row["correct"]) and row["case"]["language"] == language for row in results)
                    / sum(row["case"]["language"] == language for row in results),
                    4,
                ),
            }
            for language in ("en", "te")
        },
        "by_path": {
            path: {
                "cases": sum(row["path"] == path for row in results),
                "correct": sum(bool(row["correct"]) and row["path"] == path for row in results),
                "accuracy": round(
                    sum(bool(row["correct"]) and row["path"] == path for row in results)
                    / sum(row["path"] == path for row in results),
                    4,
                ),
                **latency_summary([row for row in results if row["path"] == path]),
            }
            for path in ("direct", "llm")
        },
        "invalid_responses": sum(bool(row["error"]) for row in results),
    }
    if args.details:
        summary["results"] = results
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
