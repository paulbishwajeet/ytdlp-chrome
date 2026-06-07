# Project Overview
**Name:** YouTube Transcript Downloader (ytdlp-chrome)

**Stack:** Chrome extension (Manifest V3 — HTML/CSS/vanilla JS) + Python 3 native messaging host. No build tooling/bundler; the extension is loaded unpacked.

**Package Manager:** None for the extension (vanilla JS, no npm). Python side has no project-level dependency manager — the only external runtime dependency is the user's locally-installed `yt-dlp` binary, invoked as a subprocess.

**Key Directories:**
- `/` (root) — extension files: `manifest.json`, `popup.html`, `popup.js`, `background.js`, `install.py`, `README.md`
- `native_host/` — Python native messaging host: `host.py` (stdio protocol + orchestration), `transcript.py` (yt-dlp invocation + VTT cleaning), `filenames.py` (sanitization + collision handling)
- `tests/` — pytest unit tests, one file per `native_host` module (`test_host.py`, `test_transcript.py`, `test_filenames.py`, `test_install.py`)
- `docs/superpowers/specs/` — design spec(s) (`2026-06-07-ytdlp-transcript-extension-design.md`)
- `docs/superpowers/plans/` — implementation plan(s) (`2026-06-07-ytdlp-transcript-extension.md`)

**Coding Conventions:**
- Python: snake_case, small focused modules with one clear responsibility, list-form `subprocess` args + `--` separator (never shell strings — avoids injection), private helpers prefixed with `_`, custom `TranscriptError` exception for user-facing error messages
- JS: camelCase, MV3 service-worker patterns (`async`/`await`, stateless background worker, one `connectNative` connection per request), DOM built via `createElement`/`textContent`/`replaceChildren` — never `innerHTML` (avoids XSS from untrusted video titles)
- Constants single-sourced across files (e.g. `HOST_NAME` must match in `background.js` and `install.py`; the extension ID is *derived* from `manifest.json`'s pinned `key`, never hardcoded separately)
- Commit messages explain *why*, not just *what*

**Testing Framework:** pytest (config in `pytest.ini`: `pythonpath = native_host`, `testpaths = tests`). Run with `python3 -m pytest -v`. Subprocess calls and module functions are mocked via `unittest.mock.patch`/`MagicMock`. No JS test framework — popup/background are verified via `node --check` syntax checks plus manual logic tracing (no headless-Chrome test setup).

**Env/Config Notes:**
- Native messaging host manifest is registered into `~/Library/Application Support/Google/Chrome/NativeMessagingHosts/com.ytdlp_chrome.host.json` by running `python3 install.py` (re-run after moving the project directory or after reloading the extension for the first time)
- Extension ID `inkelfkeafkjedjabkhilgndlmdaaimp` is deterministic — derived via SHA-256 of the pinned RSA key in `manifest.json`
- Chrome launches the native host with a **minimal PATH** that excludes user-local install dirs (`~/.local/bin`) and may resolve `python3` to macOS's old bundled 3.9.6 — `transcript.py` works around both issues (see `_resolve_yt_dlp_path` / `_find_modern_python3`)
- Host log for debugging: `~/.ytdlp_chrome_host.log`
- Always `rm -rf __pycache__ tests/__pycache__ native_host/__pycache__ .pytest_cache` before "Load unpacked" in Chrome — directories starting with `_` make Chrome refuse to load the extension

**Modules/Features List:**
- `manifest.json` / `popup.html` / `popup.js` / `background.js` — extension UI & messaging relay
- `native_host/host.py` — native messaging stdio protocol + request orchestration
- `native_host/transcript.py` — yt-dlp subprocess invocation, VTT parsing/cleaning (rolling-window dedup), language-track selection
- `native_host/filenames.py` — title sanitization, collision-avoiding path resolution
- `install.py` — registers native host manifest with Chrome, derives extension ID from pinned key
