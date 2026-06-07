# Project Overview
**Name:** YouTube Transcript Downloader (repo directory name: `ytdlp-chrome`; extension display name in `manifest.json`: "YouTube Transcript Downloader", version `1.0.0`)

**Stack:**
- Chrome extension, Manifest V3 — plain HTML/CSS/vanilla JS (`popup.html`, `popup.js`, `background.js`), no framework, no bundler/build step (loaded unpacked directly from the repo root)
- Python 3 native messaging host (`native_host/`) communicating with the extension over the standard stdio length-prefixed-JSON protocol
- External runtime dependency: the user's locally-installed `yt-dlp` binary, invoked as a subprocess (not vendored, not pinned to a version)

**Package Manager:** None present — no `package.json`, `requirements.txt`, `Pipfile`, or `pyproject.toml` exist in the repo. The extension has zero JS dependencies (vanilla JS only). The Python host has zero third-party dependencies (only stdlib: `json`, `os`, `re`, `struct`, `subprocess`, `shutil`, `glob`, `tempfile`, `traceback`, `hashlib`, `base64`, `stat`). `yt-dlp` is expected to already be installed on the user's machine (see `README.md` Prerequisites) — not declared/managed by this project.

**Key Directories:**
- `/` (repo root) — extension source: `manifest.json`, `popup.html`, `popup.js`, `background.js`; plus `install.py`, `pytest.ini`, `README.md`, `.gitignore`
- `native_host/` — Python native messaging host package (run via `pythonpath = native_host` in `pytest.ini`, imported as top-level modules `host`, `transcript`, `filenames`):
  - `host.py` — stdio protocol (`read_message`/`send_message`), request dispatch (`main`), orchestration (`handle_fetch_transcript`), error logging to `~/.ytdlp_chrome_host.log`
  - `transcript.py` — `yt-dlp` subprocess invocation (`fetch_subtitle_text`), interpreter-resolution fallbacks (`_resolve_yt_dlp_path`, `_find_modern_python3`, `_python3_version`), VTT parsing/cleaning (`clean_vtt`, `_overlap_length`), English-track filename filtering (`_is_english_subtitle_file`)
  - `filenames.py` — `sanitize_title`, `resolve_unique_path` (collision-avoiding `<title> (1).txt` style naming)
- `tests/` — pytest suite, one file per `native_host` module: `test_host.py`, `test_transcript.py`, `test_filenames.py`, plus `test_install.py` (tests the root-level `install.py`)
- `docs/superpowers/specs/` — design spec: `2026-06-07-ytdlp-transcript-extension-design.md`
- `docs/superpowers/plans/` — implementation plan: `2026-06-07-ytdlp-transcript-extension.md`
- `context/` — this directory (hand-maintained orientation notes)
- `.claude/` — local Claude Code settings (`settings.local.json`, permission allowlist for this project)

**Coding Conventions** (observed directly in the source, not assumed):
- **Python:** snake_case names; small, single-responsibility modules; module-level compiled regexes named `_SOMETHING_RE`; private helpers prefixed `_` (e.g. `_overlap_length`, `_resolve_yt_dlp_path`); a single custom exception type `TranscriptError` carries all user-facing error text; `subprocess.run` always called with **list-form args + a literal `--` separator** before the URL (`['yt-dlp', ..., '--', url]`) — never shell strings, to prevent argument/command injection; comments are used sparingly and only to explain *why* (e.g. why `_SUB_LANGS` entries are anchored with `$`, why `_COMMON_INSTALL_DIRS` is needed)
- **JavaScript:** camelCase; MV3 service-worker idioms — `async`/`await` (`chrome.tabs.query`), a stateless background worker that opens one `chrome.runtime.connectNative` connection per request and disconnects after responding, `return true` from `onMessage` listeners to keep the async `sendResponse` channel open, a `responded` guard flag to prevent double-calling `sendResponse` from both `onMessage` and `onDisconnect`; all DOM construction goes through `createElement` / `textContent` / `replaceChildren` — **never `innerHTML`**, specifically to avoid XSS from untrusted YouTube video titles
- **Cross-file invariants (single source of truth):** `HOST_NAME = 'com.ytdlp_chrome.host'` must match between `background.js` and `install.py`; the extension ID `inkelfkeafkjedjabkhilgndlmdaaimp` is never hardcoded as a constant — `install.py` *derives* it at install time from the pinned RSA `key` in `manifest.json` (`extension_id_from_key`)
- **Commits:** imperative mood, explain *why* a change was made (motivation/root cause) rather than restating the diff — see `git log` for examples (e.g. `c34b290`, `8bd33bf`)

**Testing Framework:**
- `pytest` (currently `pytest 9.0.2` under Python `3.13.5` in this environment — version not pinned anywhere in the repo)
- Configured via `pytest.ini`: `pythonpath = native_host`, `testpaths = tests` (lets test files `import` host-module names directly, e.g. `from transcript import ...`)
- Run with: `python3 -m pytest -v` (or `-q`)
- `tests/test_install.py` is the one exception — it manually prepends the repo root to `sys.path` (`sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))`) because `install.py` lives at the repo root, outside `native_host`
- Mocking conventions: `unittest.mock.patch`/`MagicMock` for patching `subprocess.run` and module-level functions (e.g. `patch('transcript.subprocess.run', ...)`, `patch('transcript._resolve_yt_dlp_path', ...)`); `monkeypatch.setattr('host.fetch_subtitle_text', ...)` for swapping orchestration dependencies; `tmp_path` fixture used throughout for filesystem-touching tests (no real `~/Downloads` writes in tests)
- No JavaScript test framework or headless-browser test harness exists. `popup.js`/`background.js` were verified only via `node --check` syntax validation plus manual logic tracing — **live browser/UI testing is a manual, human-driven step** (see `README.md` Setup/Usage; also flagged as deferred in `docs/superpowers/plans/...`)

**Env/Config Notes:**
- Native messaging host registration: `python3 install.py` writes `~/Library/Application Support/Google/Chrome/NativeMessagingHosts/com.ytdlp_chrome.host.json` (macOS path — hardcoded in `install.py`'s `native_messaging_dir()`; **no Windows/Linux path handling exists** — `[?]` whether that's intentionally out of scope or just unaddressed)
- Extension ID `inkelfkeafkjedjabkhilgndlmdaaimp` is deterministic, derived via SHA-256 of the pinned RSA public key in `manifest.json`'s `key` field (see `install.extension_id_from_key`)
- **Chrome launches the native host with a minimal `PATH`** that excludes user-local install dirs like `~/.local/bin` and may resolve a bare `python3` to macOS's old bundled `3.9.6` rather than a modern interpreter — `transcript.py` works around both problems:
  - `_resolve_yt_dlp_path()` checks `shutil.which` then falls back to `_COMMON_INSTALL_DIRS` (`~/.local/bin`, `/opt/homebrew/bin`, `/usr/local/bin`, `/usr/bin`)
  - `_find_modern_python3()` / `_python3_version()` locate a Python ≥ 3.10 (`_PYTHON3_CANDIDATES`: `/opt/homebrew/bin/python3`, `/usr/local/bin/python3`, `~/.local/bin/python3`) and retry the `yt-dlp` invocation under it when the subprocess reports `"unsupported version of Python"`
- Host error/debug log: `~/.ytdlp_chrome_host.log` (written by `host.log_exception`, only on unexpected/uncaught exceptions)
- Output is always written to `~/Downloads` (hardcoded default in `host.handle_fetch_transcript`, overridable only via the `downloads_dir` parameter for tests) — no user-configurable output directory
- **Before "Load unpacked" in `chrome://extensions`,** remove Python bytecode caches: `rm -rf __pycache__ tests/__pycache__ native_host/__pycache__ .pytest_cache` — Chrome refuses to load any unpacked-extension directory containing a file/folder name starting with `_` ("Filenames starting with '_' are reserved for use by the system")
- `.gitignore` covers `__pycache__/`, `*.pyc`, `.pytest_cache/`, `.DS_Store`

**Modules/Features List:**
1. **Extension UI & messaging** — `manifest.json` (MV3 config, permissions, pinned key), `popup.html`/`popup.js` (YouTube watch-page detection via `WATCH_URL_RE`, title display/truncation, "Download Transcript" button + status text), `background.js` (stateless relay between popup and native host via `chrome.runtime.connectNative`)
2. **Native messaging host orchestration** — `native_host/host.py` (stdio protocol, `main` dispatch loop, `handle_fetch_transcript` pipeline: fetch → clean → sanitize → write → respond, exception-to-error-message mapping, logging)
3. **Transcript fetching & cleaning** — `native_host/transcript.py` (`yt-dlp` subprocess invocation with English-only `--sub-langs`, `yt-dlp`/Python interpreter path resolution and retry-on-version-mismatch, VTT structural-line stripping, rolling-window overlap deduplication into flowing plain-text prose, English-vs-translated-track filename filtering)
4. **Filename handling** — `native_host/filenames.py` (`sanitize_title`: illegal-char replacement, whitespace collapsing, length truncation, fallback to `'transcript'`; `resolve_unique_path`: collision-avoiding ` (1)`, ` (2)`, … suffixing)
5. **Install/setup tooling** — `install.py` (derives extension ID from the manifest key, chmods the host script executable, writes the native-messaging-host registration manifest; macOS-only path)

**Open questions / unverified ([?]):**
- `[?]` Whether Windows/Linux support for `install.py` and the native-messaging-host directory was deliberately scoped out (the design spec's "Out of Scope" section doesn't mention OS support explicitly; only a macOS path is implemented and tested)
- `[?]` Whether `yt-dlp`'s version is expected/assumed to be reasonably current — no minimum version is checked or documented beyond "installed and on PATH"
