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
