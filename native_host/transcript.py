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
