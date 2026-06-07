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
