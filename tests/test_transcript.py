from unittest.mock import MagicMock, patch

import pytest

from transcript import TranscriptError, clean_vtt, fetch_subtitle_text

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
