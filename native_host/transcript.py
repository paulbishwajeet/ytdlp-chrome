import glob
import os
import re
import subprocess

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
