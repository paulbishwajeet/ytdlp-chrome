import glob
import os
import re
import shutil
import subprocess

_CUE_TIMING_RE = re.compile(r'-->')
_TAG_RE = re.compile(r'<[^>]+>')
_METADATA_LINE_RE = re.compile(r'^(Kind|Language):')

# Matches genuine English caption-track language codes (auto-generated "en",
# original-language "en-orig", regional variants like "en-US"). Deliberately
# excludes auto-translated tracks such as "en-de-DE" or "en-ja", whose codes
# also start with "en" (English is the *source* language) but whose cue text
# is in another language.
_ENGLISH_LANG_CODE_RE = re.compile(
    r'^en(-orig|-US|-GB|-CA|-AU|-NZ|-IE|-IN|-ZA)?$'
)
_VTT_FILENAME_LANG_RE = re.compile(r'\.([A-Za-z-]+)\.vtt$')

# yt-dlp matches each comma-separated --sub-langs entry against available
# language codes with re.match (prefix match), so each entry is anchored with
# a trailing "$" to request only genuine English tracks -- never translation
# tracks like "en-de-DE" (which a bare "en.*" would also match and attempt to
# download, wasting requests and risking spurious failures on rate limits).
_SUB_LANGS = ','.join(f'{code}$' for code in (
    'en', 'en-orig', 'en-US', 'en-GB', 'en-CA', 'en-AU', 'en-NZ', 'en-IE', 'en-IN', 'en-ZA',
))

# Chrome launches native messaging hosts with a minimal PATH (it does not
# inherit the user's shell PATH), so a plain "yt-dlp" lookup commonly fails
# even when it works fine in a terminal. Check these common install
# locations as a fallback before giving up.
_COMMON_INSTALL_DIRS = (
    os.path.expanduser('~/.local/bin'),
    '/opt/homebrew/bin',
    '/usr/local/bin',
    '/usr/bin',
)


def _resolve_yt_dlp_path():
    found = shutil.which('yt-dlp')
    if found:
        return found
    for directory in _COMMON_INSTALL_DIRS:
        candidate = os.path.join(directory, 'yt-dlp')
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    return None


_UNSUPPORTED_PYTHON_RE = re.compile(r'unsupported version of Python', re.IGNORECASE)
_MIN_PYTHON_VERSION = (3, 10)

# yt-dlp's standalone script has a "#!/usr/bin/env python3" shebang, which
# under Chrome's minimal native-host PATH can resolve to an old system Python
# (e.g. macOS's bundled 3.9) even though a newer interpreter exists elsewhere.
# These are common locations for a modern Python 3 on macOS.
_PYTHON3_CANDIDATES = (
    '/opt/homebrew/bin/python3',
    '/usr/local/bin/python3',
    os.path.expanduser('~/.local/bin/python3'),
)


def _python3_version(python_path):
    try:
        result = subprocess.run(
            [python_path, '-c', 'import sys; print(*sys.version_info[:2])'],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except OSError:
        return None
    if result.returncode != 0:
        return None
    try:
        return tuple(int(part) for part in result.stdout.split()[:2])
    except ValueError:
        return None


def _find_modern_python3():
    for candidate in _PYTHON3_CANDIDATES:
        version = _python3_version(candidate)
        if version and version >= _MIN_PYTHON_VERSION:
            return candidate
    return None


class TranscriptError(Exception):
    pass


def clean_vtt(vtt_text):
    words = []
    for raw_line in vtt_text.splitlines():
        line = raw_line.strip()
        if (
            not line
            or line == 'WEBVTT'
            or _METADATA_LINE_RE.match(line)
            or line.isdigit()
            or _CUE_TIMING_RE.search(line)
        ):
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


def fetch_subtitle_text(url, workdir):
    yt_dlp_path = _resolve_yt_dlp_path()
    if yt_dlp_path is None:
        raise TranscriptError('yt-dlp is not installed or not on PATH.')

    output_template = os.path.join(workdir, '%(id)s')
    command = [
        yt_dlp_path, '--skip-download',
        '--write-subs', '--write-auto-subs',
        '--sub-langs', _SUB_LANGS, '--sub-format', 'vtt',
        '-o', output_template, '--', url,
    ]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=120)
    except FileNotFoundError:
        raise TranscriptError('yt-dlp is not installed or not on PATH.')

    if result.returncode != 0 and _UNSUPPORTED_PYTHON_RE.search(result.stderr):
        # yt-dlp's own "#!/usr/bin/env python3" shebang resolved to a Python
        # older than its minimum (3.10). Retry by running the script
        # explicitly under a modern interpreter located elsewhere.
        modern_python3 = _find_modern_python3()
        if modern_python3:
            result = subprocess.run([modern_python3] + command, capture_output=True, text=True, timeout=120)

    if result.returncode != 0:
        stderr_lines = result.stderr.strip().splitlines()
        summary = stderr_lines[-1] if stderr_lines else 'unknown error'
        raise TranscriptError(f'Failed to fetch transcript: {summary}')

    vtt_files = sorted(
        path for path in glob.glob(os.path.join(workdir, '*.vtt'))
        if _is_english_subtitle_file(path)
    )
    if not vtt_files:
        raise TranscriptError('No English captions available for this video.')

    with open(vtt_files[0], encoding='utf-8') as fh:
        return fh.read()


def _is_english_subtitle_file(path):
    match = _VTT_FILENAME_LANG_RE.search(os.path.basename(path))
    return bool(match and _ENGLISH_LANG_CODE_RE.match(match.group(1)))
