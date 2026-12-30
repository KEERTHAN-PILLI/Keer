# KEER project context

Last reviewed: 2026-12-30

Last baseline/context review: 2026-12-31 (local Windows machine; see results below).
Phase 1 model selection, compact JSON, direct routing, and exclusive residency changes are implemented on `Test`; no merge or push has been performed.

## Objective and constraints

KEER is a free, local-first Windows desktop agent inspired by Skydive. The target machine is Windows 11 with a Ryzen 5 5500U, 8 GB RAM, and AMD integrated graphics. The application must remain compatible with Python 3.10+. The primary LLM target is Qwen3 1.7B; Qwen3 4B Instruct is an optional advanced reasoning model. Inference must use locally installed Ollama or llama.cpp, with no paid API, API key, silent model download, or required cloud service.

The design priorities are low latency, low prompt/output token use, safe allowlisted execution, visible finite microphone listening, and honest reporting of unsupported capabilities. English and Telugu voice commands are in scope. Telugu speech output remains explicitly unavailable until a tested offline Telugu voice is present.

## Current repository state

Development is on `Test`, based on commit `63c67ce` (`Launch KEER with live voice status window`). The working tree contains the Phase 1 changes listed here. The repository contains a Python package under `src/keer`, test modules, setup and architecture docs, and `pyproject.toml` with pytest/Ruff development dependencies.

### Implemented

- CLI entry points for a Tk GUI, terminal continuous listening, manual press-Enter recording, text demo, microphone listing, explicit Whisper model download, and Ollama model check.
- Tk GUI with a live microphone state, transcript and activity log, Start/Stop controls, and listener work on a background thread. Normal GUI launch starts listening after the window appears; Stop is available in the UI.
- Finite 16 kHz mono microphone recordings with range validation and PortAudio stop/cleanup in a `finally` block.
- Multilingual `faster-whisper` transcription, CPU int8, local-files-only loading, VAD, beam size 1, and explicit opt-in download command.
- English Windows speech through `pyttsx3`; Telugu output is text-only and identified as unavailable.
- English/Telugu wake phrase recognition and a single-action command loop.
- A direct-command fast path for common English/Telugu app, folder, website, volume, and scroll requests.
- Local Ollama HTTP integration with constrained JSON schema, short context and output settings, primary `think: false` / advanced `think: true`, response parsing, and local model presence check.
- Qwen3 1.7B as the default model, optional Qwen3 4B Instruct through `--advanced-reasoning`, and explicit model override. The primary defaults to 10 minutes warm; the advanced model defaults to immediate unload.
- Ollama residency is exclusive for these two KEER model roles: listener startup and fallback inference inspect `/api/ps`, unload the other Qwen role if loaded, then warm the selected primary with a 2,048-token context. A user-supplied keep-alive override remains available.
- A shortened fallback prompt that clarifies website URL handling, truncates command input to 500 characters, and returns only action/target/URL from the LLM. KEER builds short replies locally. Primary `num_predict` is 48; advanced reasoning gets 96.
- A local 30-case bilingual intent benchmark at `benchmarks/intent_benchmark.py`, which reports exact-intent accuracy, route, latency percentiles, and Ollama token/load metrics without executing desktop actions.
- Desktop action validation for a fixed app/folder/action set; direct process argument lists for apps; HTTPS-only website opening that rejects embedded credentials and malformed schemes.
- Tests cover wake phrase parsing, selected direct commands, invalid actions/apps/URLs, ignored irrelevant URL fields, model unload callback, basic response text, settings range validation, and one listener flow.
- `.gitignore` excludes common local model, recording, screenshot, DB, environment, and secret artifacts.

### Not implemented yet

- Peak-memory monitoring during real continuous listening and full voice/action cycles.
- Screen capture, change detection, perceptual hashing, OCR (RapidOCR), and structured screen context sent to the LLM.
- Windows UI Automation and Playwright browser DOM automation.
- SQLite screen memory, reusable workflow storage/replay, multi-step workflows, and workflow invalidation.
- Temporary screen recording and reliable automatic cleanup.
- Action verification, bounded automatic recovery, sensitive-action classification/confirmation, and local credential storage.
- A real asynchronous/event-driven task architecture beyond the GUI's worker thread and event queue.
- A held-out bilingual accuracy data set. The current benchmark is a smoke set, and end-to-end verified-action latency and broad accuracy remain unmeasured.

## Architecture as it exists today

`keer.__main__` parses CLI options and launches `ui.app` by default. The GUI creates `core.assistant.Assistant` on a daemon worker. The assistant captures repeated finite chunks through `audio.microphone`, transcribes each with `audio.transcription`, watches for the Jarvis wake phrase, then passes one command to `llm.ollama.OllamaBrain`. The brain first tries a direct regex/phrase intent mapping; otherwise it sends a compact constrained chat request to `127.0.0.1:11434`. `tools.desktop.DesktopTools` checks the parsed intent against registered sets and executes the action. GUI events are queued and rendered on the Tk thread.

Important current defaults and lifecycle behavior:

- `Assistant` and the CLI default to `qwen3:1.7b`; `--advanced-reasoning` selects `qwen3:4b-instruct`, and `--ollama-model` overrides either.
- `OllamaBrain.understand` uses `10m` for the primary and `0` for the optional advanced model by default. `prepare_model` unloads the other KEER Qwen role and warms the primary with `num_ctx: 2048`.
- Before any fallback LLM request, `Assistant` passes `Transcriber.unload`; this reduces peak memory but causes the ASR model to be loaded again when listening resumes.
- Model prompts use a JSON schema, temperature 0, `num_ctx: 2048`, `num_predict: 48`, and truncate commands to 500 characters. The direct intent path bypasses inference for matched commands.
- The desktop tool layer uses Windows process launch, Explorer, browser launch, and virtual key events. It does not use UI Automation or Playwright.
- The listener processes sequential finite chunks. The GUI remains responsive via a worker thread, but transcription, model calls, speech, and actions are not a general async task pipeline.

## Findings: architecture and performance risks

1. **ASR/LLM coexistence leaves limited RAM headroom.** KEER now unloads the other Qwen role before using the selected model. Whisper small plus warm 1.7B left about 933 MB free in one snapshot, so full peak-memory monitoring remains open.
2. **ASR reload cost.** Whisper is unloaded before fallback LLM calls, but the listener transcribes the next chunk immediately after each command. That trades RAM headroom for a reload on the next utterance; there is no memory-aware policy or benchmark to show whether it helps.
3. **Chunked wake detection adds latency and may split commands.** The assistant records fixed 5-second chunks, and the wake word can arm the next chunk. There is no streaming VAD/partial transcript path or latency measurement.
4. **Direct matching is fast but broad.** Several phrase checks use substring matching (`open`, `volume`, aliases), which can misclassify longer or negated requests; one broad negation guard punts some requests to the LLM. Direct intent accuracy and false execution cases are not systematically measured.
5. **Tool execution is allowlisted but verification is shallow.** A successful `Popen`, `webbrowser.open_new_tab`, or virtual key call is treated as success without checking resulting UI state. `unmute` is currently a toggle key, not a guaranteed unmute state. There is no confirmation framework for future sensitive actions.
6. **Potential robustness issues.** `check_model` assumes Ollama's response has a list-shaped `models` field; model tags may differ by exact tag/name. The GUI worker is daemonized and window close destroys the UI immediately after requesting stop. The listener's capture stop depends on `sd.stop()` interrupting blocking capture. These paths deserve targeted tests when implementation starts.
7. **Tests do not exercise hardware or failure boundaries.** Coverage is small and does not validate microphone cleanup on exceptions, model response edge cases, GUI responsiveness/stop, Windows execution outcomes, security confirmation, or performance. No benchmark fixtures or representative English/Telugu command accuracy set exists.
8. **Benchmark coverage remains narrow.** Current tests and short model samples do not replace a bilingual evaluation set or end-to-end action verification benchmarks.

## Phase 0 baseline and decisions

### Environment checked

- Windows 11 machine reports an AMD Ryzen 5 5500U, 6 cores / 12 logical processors, AMD Radeon integrated graphics, and 7,866,011,648 bytes of physical RAM (about 7.33 GiB usable by Windows).
- Python 3.10.11 is available and the project `.venv` has the app dependencies, pytest 8.4.2, and Ruff 0.17.8. The global Python environment does not have pytest, which is why checks must use `.venv` or an activated project environment.
- Ollama 0.40.26 is running at its local endpoint. The user installed `qwen3:1.7b` (Q4_K_M, 1.4 GB on disk; Ollama reports 2.0B parameters and a 40,960-token context) and `qwen3:4b-instruct` (Q4_K_M, 2.5 GB on disk; 4.0B parameters and a 262,144-token context). `OllamaBrain('qwen3:1.7b').check_model()` and `OllamaBrain('qwen3:4b-instruct').check_model()` both passed against the local Ollama API. The user initiated both installs; no model was downloaded without their instruction.
- The official Ollama library exposes `qwen3:1.7b` and `qwen3:4b-instruct` tags. Use these explicit tags for the requested primary and optional advanced roles, subject to the planned local install and compatibility check. Sources: [Qwen3 1.7B](https://ollama.com/library/qwen3%3A1.7b) and [Qwen3 4B Instruct](https://ollama.com/library/qwen3%3A4b-instruct).

### Baseline checks and inference sample

- `.\.venv\Scripts\python -m pytest`: **20 passed** in 2.05 seconds.
- `.\.venv\Scripts\ruff check .`: **All checks passed**.
- Three local Ollama `/api/chat` calls using `qwen3:4b`, a 29-token prompt, `think: false`, `num_ctx: 512`, `num_predict: 24`, and `keep_alive: 0` took 18.96, 19.47, and 14.32 seconds wall time. Ollama reported model-load durations of 14.55, 14.51, and 9.48 seconds; output decode rates were 6.54, 5.43, and 5.59 tokens/second. Each returned 18 tokens. These are three cold/unload-policy samples, not a stable warmed benchmark.
- One call through the actual `OllamaBrain.understand` fallback path on `please launch the notes editor` took 24.86 seconds, including 9.53 seconds model load. It used 155 prompt tokens, emitted 56 tokens (6.61 tokens/second), and returned `unsupported` instead of `open_app/notepad`. This is one observed failure and does not establish an overall accuracy rate.
- During one live post-start snapshot, `llama-server` used about 724 MB working set and the Ollama service about 50 MB. This was not sampled as a peak and excludes app/ASR memory, so it is not a full memory benchmark.

### Decisions for subsequent phases

- Primary tag: `qwen3:1.7b` (installed and locally verified). Optional advanced tag: `qwen3:4b-instruct` (installed and locally verified). Keep model installation explicit; do not download either tag automatically.
- The primary is warm for 10 minutes by default. Short local samples favor 1.7B for speed and the tested fallback command. Avoid selecting 4B unless needed; compare warm primary performance against memory while Whisper is both resident and unloaded. Prevent simultaneous 1.7B/4B residency if measurements show pressure.
- Initial screen access will be user-task initiated. No continuous screenshot collection by default. Use a bounded configurable capture interval only during an active screen task, deduplicate with perceptual hashes, send OCR/structured text first, and avoid retaining raw screenshots by default.
- Proposed initial retention policy: persist no screenshots or screen recordings; make screen-summary retention configurable with a short default (7 days); save a reusable workflow only after user approval; provide a clear delete-memory action. Never put credentials or secret values in memory/workflows.
- Sensitive-action confirmation applies at minimum to sending/publishing content, purchases/payments, destructive deletion or overwrite, credential/account/security changes, and permission/access changes. The confirmation must show the concrete action and target before execution.
- Baseline results show cold model load dominates the current command fallback. Phase 1 should first measure direct-route latency and warm 1.7B latency, then decide the ASR/LLM coexistence policy from total memory measurements. Phase 0 did not establish full task accuracy or peak RAM.

### Repeatable benchmark protocol

Keep benchmark cases local and run on AC power with the same Windows power mode, app version, Ollama version, model quantization, prompt, and capture chunk settings. Close unrelated heavy workloads and note any variation. Benchmark direct routes separately from model fallback, because combining them hides the fast-path benefit.

1. Record host/OS/Python/Ollama/model identifiers and whether the LLM and Whisper are already loaded.
2. For each model, run 3 cold calls (explicit unload between calls) and 10 warm calls (one explicit load, then keep the model resident). Record end-to-end wall time, Ollama load/prompt/decode durations and token counts, output tokens/second, and parse/action success. Report median and p95, not only the fastest run.
3. Run 10 repetitions per direct command and 10 per LLM fallback. Measure from completed transcript to validated intent and, where hardware integration is permitted, to verified action. Keep microphone/ASR latency as a separate measure from intent/action latency.
4. Sample the KEER process and Ollama/runner working sets every 100 ms during a 5-minute idle-listening window and during 10 command cycles. Record peak process working set and system available RAM. Note shared integrated-GPU memory limits and any paging; a single process snapshot is not a peak.
5. Use a fixed bilingual set with at least 30 utterances (balanced English/Telugu), each carrying an exact expected action/parameters or an expected safe refusal. Report exact-intent accuracy, unsafe false-positive count, refusal accuracy, and language-specific accuracy. Do not tune prompts on the held-out set.
6. Repeat the full run after a change to model residency, prompt/schema, ASR lifecycle, screen/OCR, or automation. Preserve raw results as local CSV/JSON if desired; do not commit user audio, screenshots, recordings, databases, or secrets.

The fixed local benchmark is a smoke set, not a held-out independent evaluation. It checks validated intents but does not execute actions or include microphone/ASR latency. Full voice-to-verified-action latency and peak-memory-over-time measurements remain open.

### Bilingual routing smoke set

`benchmarks/intent_benchmark.py` runs 30 typed English/Telugu utterances (15 per language), split among direct routing and selected LLM fallbacks. On this host after the direct phrase additions and compact action-only JSON change:

| Model | Overall | English | Telugu | Direct | LLM fallback (n=3) | Fallback median / p95 |
| --- | --- | --- | --- | --- | --- | --- |
| `qwen3:1.7b` | 29/30 (96.7%) | 14/15 | 15/15 | 27/27 | 2/3 | 3.01 s / 3.43 s |
| `qwen3:4b-instruct` | 29/30 (96.7%) | 14/15 | 15/15 | 27/27 | 2/3 | 15.24 s / 17.13 s |

No malformed JSON responses were observed in these final smoke-set runs after removing model-written reply text from the schema. Model fallback remains based on only three deliberately indirect commands; both models got 2/3. The tiny, internally assembled sample should not be treated as a general accuracy claim. Under the memory-safe default policy, 4B has thinking enabled and unloads after every fallback, accounting for its higher latency.

With `qwen3:1.7b` warm, measured free physical memory varied from about 1,600 to 2,850 MB while Whisper was unloaded. Loading local Whisper `small` alongside warm 1.7B left 933 MB available (87% OS memory load) in the latest snapshot. An integration check preloaded both Qwen roles, then confirmed `prepare_model` evicted the non-selected role and kept only 1.7B loaded; selecting the advanced role unloaded 1.7B without preloading 4B. Peak memory and full idle-listening memory over time remain unmeasured.

### Phase 1 model comparison (same local host)

The sample used a constrained JSON action request, `think: false`, `num_ctx: 2048`, `num_predict: 64`, with three calls per model and residency mode. Cold runs requested immediate unload (`keep_alive: 0`); warm runs requested 10 minutes. These are short samples, not a fixed bilingual accuracy evaluation.

| Model / mode | Observed wall-time sample | Load-time sample | Output rate | Notes |
| --- | --- | --- | --- | --- |
| `qwen3:1.7b`, cold | 7.1–11.4 s | 3.7–7.2 s | 13.0–16.3 tok/s | Returned the intended action/target in this constrained prompt. |
| `qwen3:1.7b`, warm | 2.5–5.8 s | 0.014–2.97 s | 17.5–19.1 tok/s | Later two calls were 2.5–2.7 s with 0.014–0.021 s load. |
| `qwen3:4b-instruct`, cold | 14.8–43.6 s | 7.1–13.7 s | 1.6–6.9 tok/s | Returned a fabricated Notepad website in the test response; non-website URL is dropped by KEER. |
| `qwen3:4b-instruct`, warm | 5.1–14.5 s | 0.018–6.91 s | 7.3–8.7 tok/s | Later two calls were about 5.1 s. |

With the shortened production prompt, `please launch the notes editor` used 121 prompt / 27 output tokens on warm 1.7B and returned `open_app/notepad` in 6.13 s. The same command used 113 prompt / 30 output tokens on warm 4B Instruct and returned `open_app/desktop` in 12.09 s. This sample favors 1.7B both for speed and this command, but it is one input and not a general accuracy score.

Before the exclusive policy was added, Ollama reported both models resident at 1.6 GB (`qwen3:1.7b`) plus 2.9 GB (`qwen3:4b-instruct`). That earlier state left little headroom and motivated `prepare_model`. The policy is now integration-checked; Whisper small plus primary leaves about 933 MB free in a current snapshot. Full peak and continuous-listening memory tests remain open.

## Proposed target architecture

Keep the existing package as the foundation and add narrow components rather than replacing working voice behavior:

- `config`: explicit primary/advanced model settings, local service settings, capture/OCR limits, and safety policy.
- `audio`: retain finite capture and current multilingual ASR initially; measure ASR model residency and chunk settings before changing them.
- `core`: command router that resolves deterministic known commands first, then invokes compact LLM intent/planning only for ambiguous supported requests; workflow lookup before inference; bounded verification/recovery.
- `llm`: provider adapter for Ollama/llama.cpp-compatible local inference with explicit primary and optional advanced model selection, warm residency settings, JSON contract, token budgets, and performance telemetry.
- `screen`: finite capture, perceptual hash/change threshold, duplicate suppression, optional temporary recording lifecycle, and privacy-aware cleanup.
- `vision`: RapidOCR adapter returning compact structured text/regions; prefer OCR/metadata to full image prompt input.
- `automation`: registered and validated Windows UI Automation actions plus Playwright browser actions, with timeouts and postcondition checks.
- `memory`: SQLite schema for screen summaries and reusable workflows, with migration/versioning, retention/cleanup, and no committed DB.
- `security`: confirmation gate and credential access abstraction that keeps secrets out of prompts, logs, screenshots, and workflow records.
- `benchmarks`: reproducible local measurements for cold/warm inference, peak process/system RAM, command-to-action latency, and task accuracy on a fixed command set.

## Phased implementation roadmap

Approval is required before implementation begins. Suggested order:

### Phase 0 — Baseline and decisions

- Preserve and characterize current supported behavior and test status.
- Completed: checked model tags/availability, recorded the host and local stack, established test/lint status, and sampled actual 4B cold-call timings.
- Initial defaults are recorded above for model tags, screen capture, retention, and sensitive-action confirmation. Measure and revise the memory policy in Phase 1.
- Phase 0 is complete for the initially installed stack. The user later installed the 1.7B and 4B Instruct models, and Phase 1 recorded a limited comparison against both. The protocol is documented; no broad optimization claim is made from these small samples.
- Deliverable: environment report, test baseline, initial decisions, measured existing-model sample, and repeatable protocol; no feature rewrite or model download.

### Phase 1 — Core performance configuration

- Completed: Qwen3 1.7B is the default; `--advanced-reasoning` selects Qwen3 4B Instruct; `--ollama-model` overrides either selection.
- Completed: primary residency is 10 minutes; advanced unloads after each request by default. `prepare_model` evicts the other KEER Qwen role and preloads the primary with a 2,048-token context.
- Completed: primary reasoning is disabled; explicit advanced reasoning is enabled with a 96-token budget. The model returns action/target/URL only; KEER creates brief localized replies.
- Completed: the 30-case smoke benchmark scores 29/30 for both models, with 27/27 direct routes right. The 3 indirect fallback cases are exploratory.
- Latest verification: 36 tests passed, Ruff passed, and `git diff --check` passed. The working tree remains on `Test`; no commit, merge, or push was made.
- Remaining: an independent held-out bilingual accuracy set, peak memory, and full voice/action latency measurements. Low free RAM with Whisper and 1.7B both resident is documented. Do not claim broad accuracy from the small smoke set.
- No merge/push: changes remain on `Test` for review and further testing.

### Phase 2 — Screen perception

- Add bounded local capture and screen-change detection using perceptual hashing.
- Suppress unchanged frames, extract text locally with RapidOCR, and expose compact structured context to the router.
- Add retention controls and temporary screen recording with automatic cleanup; do not persist screenshots by default.
- Deliverable: local screen summaries with measured duplicate suppression and OCR latency.

### Phase 3 — Desktop and browser automation

- Add registered Windows UI Automation actions and Playwright browser workflows with strict parameters, per-action timeouts, and visible status.
- Use OCR/DOM/accessibility structure before sending screen pixels to a model.
- Add postcondition verification and bounded retry/recovery for known transient failures.
- Deliverable: validated desktop/browser action set and safe verification outcomes.

### Phase 4 — Memory and reusable workflows

- Add a versioned SQLite store for screen context and successful workflows.
- Retrieve a matching workflow before LLM inference; validate all stored steps against the current action registry before replay.
- Add expiry, cleanup, and privacy controls; never store secrets in workflow records.
- Deliverable: repeatable workflows with tests for invalidation, migration, and cleanup.

### Phase 5 — Safety, quality, and release readiness

- Add a sensitive-action taxonomy, user confirmation UI, and local credential abstraction; redact secrets from logs and prompts.
- Build a bilingual command accuracy and recovery evaluation set plus repeatable speed/RAM/latency benchmarks.
- Update setup, architecture, and README docs with exact dependencies, model setup, limitations, and measurements.
- Deliverable: end-to-end acceptance report against the target hardware and all safety rules.

## Development protocol for future sessions

1. Read `AGENTS.md` and this file before changing behavior.
2. Inspect current code/tests and check the working tree; do not assume this snapshot remains current.
3. Implement only the approved phase in small, compatible changes.
4. Add/update tests for changed behavior, then run `python -m pytest` and `ruff check .` after code changes.
5. Update this file and the relevant README/docs with actual completed work, decisions, and remaining limitations.
6. Never report a planned capability or unmeasured performance gain as complete.
