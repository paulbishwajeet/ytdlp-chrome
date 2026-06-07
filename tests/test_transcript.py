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
