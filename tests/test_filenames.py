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
