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
