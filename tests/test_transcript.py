from unittest.mock import MagicMock, patch

import pytest

from transcript import TranscriptError, clean_vtt, fetch_subtitle_text, _resolve_yt_dlp_path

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


def test_clean_vtt_strips_kind_and_language_header_lines():
    vtt = (
        'WEBVTT\n'
        'Kind: captions\n'
        'Language: en\n\n'
        '00:00:00.000 --> 00:00:02.000\n'
        'hello there\n'
    )
    assert clean_vtt(vtt) == 'hello there'


def test_fetch_subtitle_text_raises_when_ytdlp_missing(tmp_path):
    with patch('transcript._resolve_yt_dlp_path', return_value=None):
        with pytest.raises(TranscriptError, match='yt-dlp is not installed'):
            fetch_subtitle_text('https://youtube.com/watch?v=abc', str(tmp_path))


def test_resolve_yt_dlp_path_prefers_path_lookup():
    with patch('transcript.shutil.which', return_value='/usr/bin/yt-dlp'):
        assert _resolve_yt_dlp_path() == '/usr/bin/yt-dlp'


def test_resolve_yt_dlp_path_falls_back_to_common_install_locations(tmp_path):
    # Chrome launches native messaging hosts with a minimal PATH that often
    # excludes user-local install directories like ~/.local/bin, so PATH
    # lookup alone (shutil.which) is not sufficient.
    candidate = tmp_path / 'yt-dlp'
    candidate.write_text('#!/bin/sh\n')
    candidate.chmod(0o755)
    with patch('transcript.shutil.which', return_value=None), \
         patch('transcript._COMMON_INSTALL_DIRS', (str(tmp_path),)):
        assert _resolve_yt_dlp_path() == str(candidate)


def test_resolve_yt_dlp_path_returns_none_when_not_found(tmp_path):
    with patch('transcript.shutil.which', return_value=None), \
         patch('transcript._COMMON_INSTALL_DIRS', (str(tmp_path),)):
        assert _resolve_yt_dlp_path() is None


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


def test_fetch_subtitle_text_ignores_auto_translated_non_english_tracks(tmp_path):
    # Defense in depth: even if yt-dlp writes out auto-translated tracks
    # whose codes start with "en-" but whose *content* is in another language
    # (e.g. "en-de-DE" = English-source captions translated to German), the
    # file-selection filter must not pick them as "English captions".
    (tmp_path / 'abc123.en-de-DE.vtt').write_text(
        'WEBVTT\n\n00:00:00.000 --> 00:00:01.000\nguten tag welt\n', encoding='utf-8'
    )
    (tmp_path / 'abc123.en-ja.vtt').write_text(
        'WEBVTT\n\n00:00:00.000 --> 00:00:01.000\nkonnichiwa\n', encoding='utf-8'
    )
    (tmp_path / 'abc123.en.vtt').write_text(
        'WEBVTT\n\n00:00:00.000 --> 00:00:01.000\nhello world\n', encoding='utf-8'
    )
    fake_result = MagicMock(returncode=0, stderr='')
    with patch('transcript.subprocess.run', return_value=fake_result):
        text = fetch_subtitle_text('https://youtube.com/watch?v=abc', str(tmp_path))
    assert text == 'WEBVTT\n\n00:00:00.000 --> 00:00:01.000\nhello world\n'


def test_fetch_subtitle_text_raises_when_only_translated_tracks_present(tmp_path):
    (tmp_path / 'abc123.en-de-DE.vtt').write_text(
        'WEBVTT\n\n00:00:00.000 --> 00:00:01.000\nguten tag welt\n', encoding='utf-8'
    )
    fake_result = MagicMock(returncode=0, stderr='')
    with patch('transcript.subprocess.run', return_value=fake_result):
        with pytest.raises(TranscriptError, match='No English captions available'):
            fetch_subtitle_text('https://youtube.com/watch?v=abc', str(tmp_path))
