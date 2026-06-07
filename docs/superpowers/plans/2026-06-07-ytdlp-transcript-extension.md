# YouTube Transcript Downloader Extension Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Chrome extension that downloads a clean, plain-text transcript of the current YouTube video (via a local Python native-messaging host that runs `yt-dlp`) into `~/Downloads`.

**Architecture:** A Manifest V3 Chrome extension (popup + background service worker) talks over `chrome.runtime.connectNative` to a Python native messaging host. The host shells out to `yt-dlp` to fetch English subtitles, parses and dedupes the VTT cues into flowing plain text, sanitizes the video title into a filename, and writes the `.txt` file directly to `~/Downloads`.

**Tech Stack:** JavaScript (Manifest V3 extension APIs), Python 3 (native host, stdio protocol), pytest (host unit tests), `yt-dlp` (external CLI dependency).

---

## Reference values (generated for this project — reuse exactly)

A fixed RSA keypair was generated so the extension's ID is deterministic. Use these exact values:

- **Manifest `key` (base64 DER public key):**
  `MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAtGnEzmkkNaNJlnZoCe4M6+RjxdLU2neZmdQrIRpzGV4ZO1l4rRuyZ+gy7jIEUdpmTG3B9Hx8Mu4QsovcN+ZgkO6u/xZ4n/vO2i2DlfW3ua8VEKIKUH8rJumDbqJBIxzAhi101HAglyVUbKWOBy60bT0mxlvszD8FzwUFdvlzzXqUFvP9imS0fajebVGTZEVUO7P/iBYI1gEUQFgQZbvSV3y9xQvD6MeWtc9rq8acw6++KYweKjGf7GSEGjLzSC8IuDI7EHx6g3fLHyB+i8YWnIU5/F4Hiid/fLiXFHOadq+zYZi4JXXBUunN5ApGV3pC9OgMOWRCO+zhzaeWPiTSfQIDAQAB`
- **Resulting extension ID:** `inkelfkeafkjedjabkhilgndlmdaaimp`

The install script computes the ID from the key at install time (single source of truth), but the value above is a known-correct fixture for its unit test.

---

## File Structure

```
ytdlp-chrome/
  manifest.json          # Extension manifest (MV3, pinned key)
  popup.html             # Popup UI markup
  popup.js               # Popup logic: detect YouTube page, trigger download
  background.js          # Service worker: relays requests to native host
  install.py             # One-time setup: registers native host with Chrome
  pytest.ini             # Points pytest at native_host/ and tests/
  native_host/
    filenames.py         # Title sanitization + collision-free path resolution
    transcript.py        # yt-dlp invocation + VTT parsing/cleaning
    host.py              # stdio protocol + request orchestration (entry point)
  tests/
    test_filenames.py
    test_transcript.py
    test_host.py
    test_install.py
  README.md              # Setup + usage instructions
```

---

### Task 1: Project scaffolding

**Files:**
- Create: `pytest.ini`
- Create: `manifest.json`
- Create: `native_host/` (empty dir, populated in later tasks)
- Create: `tests/` (empty dir, populated in later tasks)

- [ ] **Step 1: Create the directory layout**

```bash
mkdir -p native_host tests
```

- [ ] **Step 2: Write `pytest.ini`**

```ini
[pytest]
pythonpath = native_host
testpaths = tests
```

- [ ] **Step 3: Write `manifest.json`**

```json
{
  "manifest_version": 3,
  "name": "YouTube Transcript Downloader",
  "version": "1.0.0",
  "description": "Download a clean, plain-text transcript of the current YouTube video using yt-dlp.",
  "key": "MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAtGnEzmkkNaNJlnZoCe4M6+RjxdLU2neZmdQrIRpzGV4ZO1l4rRuyZ+gy7jIEUdpmTG3B9Hx8Mu4QsovcN+ZgkO6u/xZ4n/vO2i2DlfW3ua8VEKIKUH8rJumDbqJBIxzAhi101HAglyVUbKWOBy60bT0mxlvszD8FzwUFdvlzzXqUFvP9imS0fajebVGTZEVUO7P/iBYI1gEUQFgQZbvSV3y9xQvD6MeWtc9rq8acw6++KYweKjGf7GSEGjLzSC8IuDI7EHx6g3fLHyB+i8YWnIU5/F4Hiid/fLiXFHOadq+zYZi4JXXBUunN5ApGV3pC9OgMOWRCO+zhzaeWPiTSfQIDAQAB",
  "action": {
    "default_popup": "popup.html"
  },
  "background": {
    "service_worker": "background.js"
  },
  "permissions": ["nativeMessaging", "activeTab"],
  "host_permissions": ["*://*.youtube.com/*"]
}
```

- [ ] **Step 4: Verify pytest is available and runs (with no tests yet)**

Run: `python3 -m pytest -q`
Expected: `no tests ran` (exit code 5) — confirms `pytest.ini` is picked up without error. If `pytest` isn't installed, run `python3 -m pip install --user pytest` first.

- [ ] **Step 5: Commit**

```bash
git add pytest.ini manifest.json
git commit -m "Scaffold extension project: manifest, pytest config, dirs"
```

---

### Task 2: Filename sanitization module

**Files:**
- Create: `native_host/filenames.py`
- Test: `tests/test_filenames.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_filenames.py
from filenames import resolve_unique_path, sanitize_title


def test_sanitize_title_replaces_illegal_characters():
    assert sanitize_title('Q&A: "Live" <Stream> | Part 1') == 'Q&A_ _Live_ _Stream_ _ Part 1'


def test_sanitize_title_collapses_whitespace_and_trims():
    assert sanitize_title('  My   Video   Title  ') == 'My Video Title'


def test_sanitize_title_strips_trailing_dots_after_truncation():
    assert sanitize_title('Trailing dot.') == 'Trailing dot'


def test_sanitize_title_truncates_long_titles():
    long_title = 'A' * 300
    result = sanitize_title(long_title)
    assert len(result) == 150
    assert result == 'A' * 150


def test_sanitize_title_falls_back_when_empty_after_cleaning():
    assert sanitize_title('   ...   ') == 'transcript'


def test_resolve_unique_path_returns_base_name_when_free(tmp_path):
    result = resolve_unique_path(str(tmp_path), 'My Video')
    assert result == str(tmp_path / 'My Video.txt')


def test_resolve_unique_path_appends_counter_when_taken(tmp_path):
    (tmp_path / 'My Video.txt').write_text('existing')
    (tmp_path / 'My Video (1).txt').write_text('existing')

    result = resolve_unique_path(str(tmp_path), 'My Video')

    assert result == str(tmp_path / 'My Video (2).txt')
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m pytest tests/test_filenames.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'filenames'`

- [ ] **Step 3: Implement `native_host/filenames.py`**

```python
# native_host/filenames.py
import os
import re

_ILLEGAL_CHARS_RE = re.compile(r'[/\\:*?"<>|\x00-\x1f]')
_WHITESPACE_RE = re.compile(r'\s+')
_MAX_LENGTH = 150


def sanitize_title(title):
    sanitized = _ILLEGAL_CHARS_RE.sub('_', title)
    sanitized = _WHITESPACE_RE.sub(' ', sanitized).strip()
    sanitized = sanitized[:_MAX_LENGTH]
    sanitized = sanitized.strip(' .')
    return sanitized or 'transcript'


def resolve_unique_path(directory, base_name):
    candidate = os.path.join(directory, base_name + '.txt')
    if not os.path.exists(candidate):
        return candidate

    counter = 1
    while True:
        candidate = os.path.join(directory, f'{base_name} ({counter}).txt')
        if not os.path.exists(candidate):
            return candidate
        counter += 1
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m pytest tests/test_filenames.py -v`
Expected: PASS — all 7 tests green

- [ ] **Step 5: Commit**

```bash
git add native_host/filenames.py tests/test_filenames.py
git commit -m "Add filename sanitization and collision-free path resolution"
```

---

### Task 3: VTT transcript cleaning module

**Files:**
- Create: `native_host/transcript.py` (cleaning portion only — fetching added in Task 4)
- Test: `tests/test_transcript.py` (cleaning tests only — fetching tests added in Task 4)

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_transcript.py
from transcript import clean_vtt

SAMPLE_VTT = """WEBVTT

00:00:00.000 --> 00:00:02.000
hello there how

00:00:02.000 --> 00:00:04.000
how are you doing

00:00:04.000 --> 00:00:06.000
doing today my friend
"""


def test_clean_vtt_strips_header_timing_and_dedupes_overlap():
    assert clean_vtt(SAMPLE_VTT) == 'hello there how are you doing today my friend'


def test_clean_vtt_strips_inline_tags_and_cue_numbers():
    vtt = (
        'WEBVTT\n\n'
        '1\n'
        '00:00:00.000 --> 00:00:02.000\n'
        '<00:00:00.500><c> hello</c> <00:00:01.000><c>world</c>\n'
    )
    assert clean_vtt(vtt) == 'hello world'


def test_clean_vtt_concatenates_when_no_overlap():
    vtt = (
        'WEBVTT\n\n'
        '00:00:00.000 --> 00:00:02.000\n'
        'good morning everyone\n\n'
        '00:00:02.000 --> 00:00:04.000\n'
        'lets get started\n'
    )
    assert clean_vtt(vtt) == 'good morning everyone lets get started'


def test_clean_vtt_returns_empty_string_for_no_cues():
    assert clean_vtt('WEBVTT\n\n00:00:00.000 --> 00:00:02.000\n') == ''
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m pytest tests/test_transcript.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'transcript'`

- [ ] **Step 3: Implement the cleaning portion of `native_host/transcript.py`**

```python
# native_host/transcript.py
import re

_CUE_TIMING_RE = re.compile(r'-->')
_TAG_RE = re.compile(r'<[^>]+>')


class TranscriptError(Exception):
    pass


def clean_vtt(vtt_text):
    words = []
    for raw_line in vtt_text.splitlines():
        line = raw_line.strip()
        if not line or line == 'WEBVTT' or line.isdigit() or _CUE_TIMING_RE.search(line):
            continue

        cue_words = _TAG_RE.sub('', line).split()
        if not cue_words:
            continue

        overlap = _overlap_length(words, cue_words)
        words.extend(cue_words[overlap:])

    return ' '.join(words)


def _overlap_length(running, incoming):
    max_check = min(len(running), len(incoming))
    for length in range(max_check, 0, -1):
        if running[-length:] == incoming[:length]:
            return length
    return 0
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m pytest tests/test_transcript.py -v`
Expected: PASS — all 4 tests green

- [ ] **Step 5: Commit**

```bash
git add native_host/transcript.py tests/test_transcript.py
git commit -m "Add VTT parsing and overlap-deduping transcript cleaner"
```

---

### Task 4: yt-dlp subtitle fetching

**Files:**
- Modify: `native_host/transcript.py` (add `fetch_subtitle_text`)
- Modify: `tests/test_transcript.py` (add fetching tests with mocked `subprocess.run`)

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_transcript.py`:

```python
from unittest.mock import MagicMock, patch

import pytest

from transcript import TranscriptError, fetch_subtitle_text


def test_fetch_subtitle_text_raises_when_ytdlp_missing(tmp_path):
    with patch('transcript.subprocess.run', side_effect=FileNotFoundError):
        with pytest.raises(TranscriptError, match='yt-dlp is not installed'):
            fetch_subtitle_text('https://youtube.com/watch?v=abc', str(tmp_path))


def test_fetch_subtitle_text_raises_on_nonzero_exit(tmp_path):
    fake_result = MagicMock(returncode=1, stderr='ERROR: Video unavailable\n')
    with patch('transcript.subprocess.run', return_value=fake_result):
        with pytest.raises(TranscriptError, match='Failed to fetch transcript: ERROR: Video unavailable'):
            fetch_subtitle_text('https://youtube.com/watch?v=abc', str(tmp_path))


def test_fetch_subtitle_text_raises_when_no_captions_found(tmp_path):
    fake_result = MagicMock(returncode=0, stderr='')
    with patch('transcript.subprocess.run', return_value=fake_result):
        with pytest.raises(TranscriptError, match='No English captions available'):
            fetch_subtitle_text('https://youtube.com/watch?v=abc', str(tmp_path))


def test_fetch_subtitle_text_returns_vtt_file_contents(tmp_path):
    (tmp_path / 'abc123.en.vtt').write_text(
        'WEBVTT\n\n00:00:00.000 --> 00:00:01.000\nhello world\n', encoding='utf-8'
    )
    fake_result = MagicMock(returncode=0, stderr='')
    with patch('transcript.subprocess.run', return_value=fake_result):
        text = fetch_subtitle_text('https://youtube.com/watch?v=abc', str(tmp_path))
    assert 'hello world' in text
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m pytest tests/test_transcript.py -v`
Expected: FAIL with `ImportError: cannot import name 'fetch_subtitle_text'`

- [ ] **Step 3: Implement `fetch_subtitle_text` in `native_host/transcript.py`**

Add these imports at the top of the file and the function at the bottom:

```python
import glob
import os
import subprocess
```

```python
def fetch_subtitle_text(url, workdir):
    output_template = os.path.join(workdir, '%(id)s')
    try:
        result = subprocess.run(
            [
                'yt-dlp', '--skip-download',
                '--write-subs', '--write-auto-subs',
                '--sub-langs', 'en.*', '--sub-format', 'vtt',
                '-o', output_template, '--', url,
            ],
            capture_output=True,
            text=True,
            timeout=120,
        )
    except FileNotFoundError:
        raise TranscriptError('yt-dlp is not installed or not on PATH.')

    if result.returncode != 0:
        stderr_lines = result.stderr.strip().splitlines()
        summary = stderr_lines[-1] if stderr_lines else 'unknown error'
        raise TranscriptError(f'Failed to fetch transcript: {summary}')

    vtt_files = sorted(glob.glob(os.path.join(workdir, '*.vtt')))
    if not vtt_files:
        raise TranscriptError('No English captions available for this video.')

    with open(vtt_files[0], encoding='utf-8') as fh:
        return fh.read()
```

Note on manual-vs-auto preference: passing both `--write-subs` and
`--write-auto-subs` makes `yt-dlp` itself prefer manually-created captions —
it only falls back to auto-generated captions for a language when no manual
captions exist for it, and writes a single `.vtt` file per language either
way. So picking the (only) matching file here already yields "manual if
available, else auto" without extra logic in the host.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m pytest tests/test_transcript.py -v`
Expected: PASS — all 8 tests green (4 cleaning + 4 fetching)

- [ ] **Step 5: Commit**

```bash
git add native_host/transcript.py tests/test_transcript.py
git commit -m "Add yt-dlp subtitle fetching with mocked-subprocess tests"
```

---

### Task 5: Native messaging host (protocol + orchestration)

**Files:**
- Create: `native_host/host.py`
- Test: `tests/test_host.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_host.py
import io

from host import (
    TranscriptError,
    handle_fetch_transcript,
    read_message,
    send_message,
)


def test_send_then_read_round_trips_a_message():
    buffer = io.BytesIO()
    send_message({'status': 'ok', 'filename': 'video.txt'}, buffer)
    buffer.seek(0)
    assert read_message(buffer) == {'status': 'ok', 'filename': 'video.txt'}


def test_read_message_returns_none_on_empty_stream():
    assert read_message(io.BytesIO(b'')) is None


def test_handle_fetch_transcript_writes_file_and_reports_filename(tmp_path, monkeypatch):
    monkeypatch.setattr(
        'host.fetch_subtitle_text',
        lambda url, workdir: 'WEBVTT\n\n00:00:00.000 --> 00:00:01.000\nhello world\n',
    )

    request = {
        'action': 'fetchTranscript',
        'url': 'https://youtube.com/watch?v=abc',
        'title': 'My Video: Part 1',
    }

    result = handle_fetch_transcript(request, downloads_dir=str(tmp_path))

    assert result == {'status': 'ok', 'filename': 'My Video_ Part 1.txt'}
    assert (tmp_path / 'My Video_ Part 1.txt').read_text(encoding='utf-8') == 'hello world'


def test_handle_fetch_transcript_propagates_transcript_errors(tmp_path, monkeypatch):
    def boom(url, workdir):
        raise TranscriptError('No English captions available for this video.')

    monkeypatch.setattr('host.fetch_subtitle_text', boom)

    request = {
        'action': 'fetchTranscript',
        'url': 'https://youtube.com/watch?v=abc',
        'title': 'My Video',
    }

    try:
        handle_fetch_transcript(request, downloads_dir=str(tmp_path))
        assert False, 'expected TranscriptError'
    except TranscriptError as exc:
        assert str(exc) == 'No English captions available for this video.'
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m pytest tests/test_host.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'host'`

- [ ] **Step 3: Implement `native_host/host.py`**

```python
#!/usr/bin/env python3
import json
import os
import struct
import sys
import tempfile
import traceback

from filenames import resolve_unique_path, sanitize_title
from transcript import TranscriptError, clean_vtt, fetch_subtitle_text

LOG_PATH = os.path.expanduser('~/.ytdlp_chrome_host.log')


def read_message(stream):
    raw_length = stream.read(4)
    if not raw_length:
        return None
    length = struct.unpack('<I', raw_length)[0]
    return json.loads(stream.read(length).decode('utf-8'))


def send_message(message, stream):
    encoded = json.dumps(message).encode('utf-8')
    stream.write(struct.pack('<I', len(encoded)))
    stream.write(encoded)
    stream.flush()


def log_exception():
    with open(LOG_PATH, 'a', encoding='utf-8') as fh:
        fh.write(traceback.format_exc())
        fh.write('\n')


def handle_fetch_transcript(request, downloads_dir=None):
    if downloads_dir is None:
        downloads_dir = os.path.expanduser('~/Downloads')

    url = request['url']
    title = request['title']

    with tempfile.TemporaryDirectory() as workdir:
        vtt_text = fetch_subtitle_text(url, workdir)

    cleaned = clean_vtt(vtt_text)
    base_name = sanitize_title(title)

    try:
        target_path = resolve_unique_path(downloads_dir, base_name)
        with open(target_path, 'w', encoding='utf-8') as fh:
            fh.write(cleaned)
    except OSError as exc:
        raise TranscriptError(f'Could not write file to Downloads folder: {exc}')

    return {'status': 'ok', 'filename': os.path.basename(target_path)}


def main():
    message = read_message(sys.stdin.buffer)
    if message is None:
        return

    try:
        if message.get('action') != 'fetchTranscript':
            send_message({'status': 'error', 'message': 'Unknown action.'}, sys.stdout.buffer)
            return
        response = handle_fetch_transcript(message)
        send_message(response, sys.stdout.buffer)
    except TranscriptError as exc:
        send_message({'status': 'error', 'message': str(exc)}, sys.stdout.buffer)
    except Exception:
        log_exception()
        send_message(
            {'status': 'error', 'message': 'Unexpected error — see host log.'},
            sys.stdout.buffer,
        )


if __name__ == '__main__':
    main()
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m pytest tests/test_host.py -v`
Expected: PASS — all 4 tests green

- [ ] **Step 5: Make the host script executable**

```bash
chmod +x native_host/host.py
```

- [ ] **Step 6: Commit**

```bash
git add native_host/host.py tests/test_host.py
git commit -m "Add native messaging host: stdio protocol and request orchestration"
```

---

### Task 6: Install script

**Files:**
- Create: `install.py`
- Test: `tests/test_install.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_install.py
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from install import extension_id_from_key

SAMPLE_KEY = (
    'MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAtGnEzmkkNaNJlnZoCe4M6+Rjxd'
    'LU2neZmdQrIRpzGV4ZO1l4rRuyZ+gy7jIEUdpmTG3B9Hx8Mu4QsovcN+ZgkO6u/xZ4n/vO'
    '2i2DlfW3ua8VEKIKUH8rJumDbqJBIxzAhi101HAglyVUbKWOBy60bT0mxlvszD8FzwUFdv'
    'lzzXqUFvP9imS0fajebVGTZEVUO7P/iBYI1gEUQFgQZbvSV3y9xQvD6MeWtc9rq8acw6++'
    'KYweKjGf7GSEGjLzSC8IuDI7EHx6g3fLHyB+i8YWnIU5/F4Hiid/fLiXFHOadq+zYZi4JX'
    'XBUunN5ApGV3pC9OgMOWRCO+zhzaeWPiTSfQIDAQAB'
)


def test_extension_id_from_key_matches_known_value():
    assert extension_id_from_key(SAMPLE_KEY) == 'inkelfkeafkjedjabkhilgndlmdaaimp'
```

Note: `install.py` lives at the project root (outside `native_host/`), so this test inserts the project root onto `sys.path` directly rather than relying on `pytest.ini`'s `pythonpath` (which only points at `native_host/`).

- [ ] **Step 2: Run the test to verify it fails**

Run: `python3 -m pytest tests/test_install.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'install'`

- [ ] **Step 3: Implement `install.py`**

```python
#!/usr/bin/env python3
import base64
import hashlib
import json
import os
import stat

HOST_NAME = 'com.ytdlp_chrome.host'


def extension_id_from_key(key_b64):
    der = base64.b64decode(key_b64)
    digest = hashlib.sha256(der).digest()
    chars = []
    for byte in digest[:16]:
        chars.append(chr(ord('a') + (byte >> 4)))
        chars.append(chr(ord('a') + (byte & 0x0F)))
    return ''.join(chars)


def native_messaging_dir():
    return os.path.expanduser(
        '~/Library/Application Support/Google/Chrome/NativeMessagingHosts'
    )


def install():
    project_dir = os.path.dirname(os.path.abspath(__file__))

    with open(os.path.join(project_dir, 'manifest.json'), encoding='utf-8') as fh:
        extension_manifest = json.load(fh)
    extension_id = extension_id_from_key(extension_manifest['key'])

    host_script = os.path.join(project_dir, 'native_host', 'host.py')
    st = os.stat(host_script)
    os.chmod(host_script, st.st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    host_manifest = {
        'name': HOST_NAME,
        'description': 'Native messaging host for YouTube Transcript Downloader',
        'path': host_script,
        'type': 'stdio',
        'allowed_origins': [f'chrome-extension://{extension_id}/'],
    }

    target_dir = native_messaging_dir()
    os.makedirs(target_dir, exist_ok=True)
    target_path = os.path.join(target_dir, f'{HOST_NAME}.json')
    with open(target_path, 'w', encoding='utf-8') as fh:
        json.dump(host_manifest, fh, indent=2)

    print(f'Extension ID: {extension_id}')
    print(f'Installed native messaging host manifest to: {target_path}')
    print(f'Host script: {host_script}')


if __name__ == '__main__':
    install()
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `python3 -m pytest tests/test_install.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add install.py tests/test_install.py
git commit -m "Add install script that registers the native messaging host"
```

---

### Task 7: Popup UI and background service worker

**Files:**
- Create: `popup.html`
- Create: `popup.js`
- Create: `background.js`

- [ ] **Step 1: Write `popup.html`**

```html
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <style>
    body { font-family: system-ui, sans-serif; width: 280px; padding: 12px; }
    h1 { font-size: 14px; margin: 0 0 8px; font-weight: 600; }
    button { width: 100%; padding: 8px; font-size: 13px; cursor: pointer; }
    button:disabled { cursor: default; opacity: 0.6; }
    #status { margin-top: 8px; font-size: 12px; color: #555; }
  </style>
</head>
<body>
  <div id="app">
    <p id="message">Checking page…</p>
  </div>
  <script src="popup.js"></script>
</body>
</html>
```

- [ ] **Step 2: Write `popup.js`**

```javascript
const WATCH_URL_RE = /^https:\/\/(www\.)?youtube\.com\/watch\?.*\bv=/;

function stripTitleSuffix(title) {
  return title.replace(/\s*-\s*YouTube\s*$/, '');
}

function render(node) {
  document.getElementById('app').replaceChildren(node);
}

function buildNotOnYouTube() {
  const p = document.createElement('p');
  p.id = 'message';
  p.textContent = 'Open a YouTube video to use this extension.';
  return p;
}

function buildDownloadView(url, title) {
  const container = document.createElement('div');

  const heading = document.createElement('h1');
  heading.textContent = title.length > 80 ? title.slice(0, 77) + '…' : title;
  container.appendChild(heading);

  const button = document.createElement('button');
  button.textContent = 'Download Transcript';
  container.appendChild(button);

  const status = document.createElement('p');
  status.id = 'status';
  container.appendChild(status);

  button.addEventListener('click', () => {
    button.disabled = true;
    status.textContent = 'Fetching transcript…';

    chrome.runtime.sendMessage({ action: 'fetchTranscript', url, title }, (response) => {
      button.disabled = false;

      if (chrome.runtime.lastError) {
        status.textContent = `Error: ${chrome.runtime.lastError.message}`;
        return;
      }
      if (response && response.status === 'ok') {
        status.textContent = `Saved as ${response.filename} to Downloads`;
      } else {
        status.textContent = `Error: ${response ? response.message : 'no response from host'}`;
      }
    });
  });

  return container;
}

async function init() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });

  if (!tab || !tab.url || !WATCH_URL_RE.test(tab.url)) {
    render(buildNotOnYouTube());
    return;
  }

  const title = stripTitleSuffix(tab.title || 'transcript');
  render(buildDownloadView(tab.url, title));
}

init();
```

- [ ] **Step 3: Write `background.js`**

```javascript
const HOST_NAME = 'com.ytdlp_chrome.host';

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (!message || message.action !== 'fetchTranscript') {
    return false;
  }

  const port = chrome.runtime.connectNative(HOST_NAME);
  let responded = false;

  port.onMessage.addListener((response) => {
    responded = true;
    sendResponse(response);
    port.disconnect();
  });

  port.onDisconnect.addListener(() => {
    if (!responded) {
      const reason = chrome.runtime.lastError
        ? chrome.runtime.lastError.message
        : 'Native host disconnected unexpectedly.';
      sendResponse({ status: 'error', message: reason });
    }
  });

  port.postMessage({ action: 'fetchTranscript', url: message.url, title: message.title });
  return true; // keep the message channel open for the async response
});
```

- [ ] **Step 4: Load the unpacked extension and verify popup states**

In Chrome: open `chrome://extensions`, enable "Developer mode", click "Load unpacked", and select the `ytdlp-chrome` project directory.

Verify:
- The extension loads without errors and its ID shown on the card is exactly `inkelfkeafkjedjabkhilgndlmdaaimp` (confirms the pinned `key` took effect).
- Open a non-YouTube page (e.g. `https://example.com`), click the toolbar icon: popup shows "Open a YouTube video to use this extension."
- Open any YouTube watch page (e.g. `https://www.youtube.com/watch?v=dQw4w9WgXcQ`), click the toolbar icon: popup shows the video title and a "Download Transcript" button.

(Clicking "Download Transcript" will show an error at this point — the native host isn't registered with Chrome yet. That full round trip is verified in Task 8.)

- [ ] **Step 5: Commit**

```bash
git add popup.html popup.js background.js
git commit -m "Add popup UI and background service worker for transcript download"
```

---

### Task 8: README and end-to-end verification

**Files:**
- Create: `README.md`

- [ ] **Step 1: Write `README.md`**

```markdown
# YouTube Transcript Downloader

A Chrome extension that downloads a clean, plain-text transcript of the
current YouTube video using your locally installed `yt-dlp`.

## Prerequisites

- Google Chrome
- Python 3
- [`yt-dlp`](https://github.com/yt-dlp/yt-dlp) installed and available on your `PATH`
  (verify with `yt-dlp --version`)

## Setup

1. Open `chrome://extensions`, enable "Developer mode" (top right), click
   "Load unpacked", and select this project's directory.
   The extension should load with ID `inkelfkeafkjedjabkhilgndlmdaaimp`.
2. Register the native messaging host with Chrome:

   ```bash
   python3 install.py
   ```

   This writes a host manifest into Chrome's native-messaging-hosts directory
   and makes `native_host/host.py` executable. Re-run it any time you move
   the project directory.

## Usage

1. Open any YouTube video (a `youtube.com/watch?v=...` page).
2. Click the extension's toolbar icon.
3. Click "Download Transcript".
4. The cleaned transcript is saved as `<Video Title>.txt` in your `~/Downloads`
   folder. The popup shows the saved filename, or an error message if the
   video has no English captions or `yt-dlp` failed.

## Troubleshooting

- **"yt-dlp is not installed or not on PATH"** — install yt-dlp and confirm
  `yt-dlp --version` works in a terminal.
- **"No English captions available for this video"** — the video has neither
  manual nor auto-generated English captions.
- **"Unexpected error — see host log"** — check `~/.ytdlp_chrome_host.log`
  for a full traceback.
```

- [ ] **Step 2: Run the install script**

Run: `python3 install.py`
Expected output similar to:
```
Extension ID: inkelfkeafkjedjabkhilgndlmdaaimp
Installed native messaging host manifest to: /Users/<you>/Library/Application Support/Google/Chrome/NativeMessagingHosts/com.ytdlp_chrome.host.json
Host script: /Users/<you>/.../ytdlp-chrome/native_host/host.py
```

- [ ] **Step 3: Reload the extension and run the full flow on a real video**

In `chrome://extensions`, click the reload icon on the extension card (so Chrome picks up the newly registered native host). Then:

1. Open a YouTube video known to have English captions (auto-generated is fine).
2. Click the toolbar icon, then "Download Transcript".
3. Confirm the popup status changes to "Fetching transcript…" and then to
   "Saved as `<Video Title>.txt` to Downloads".
4. Open `~/Downloads` and confirm the `.txt` file exists, is named after the
   video title (sanitized), and contains continuous plain-text prose with no
   timestamps, cue markup, or repeated phrases.

- [ ] **Step 4: Verify error handling on a video without English captions**

Find a video with no English captions (or temporarily rename `yt-dlp` on your
`PATH` to simulate it being missing), repeat the click, and confirm the popup
shows a clear, human-readable error message instead of hanging or crashing.

- [ ] **Step 5: Commit**

```bash
git add README.md
git commit -m "Add README with setup, usage, and troubleshooting instructions"
```
