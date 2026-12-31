from scripts.check_changelog_prefix import validate_append


def test_changelog_append_is_accepted():
    previous = b"# Changelog\n\nold entry\n"
    current = previous + b"\nnew entry\n"
    assert validate_append(previous, current) is True


def test_changelog_rewrite_is_rejected():
    previous = b"# Changelog\n\nold entry\n"
    current = b"# Changelog\n\nrewritten entry\n"
    assert validate_append(previous, current) is False


def test_changelog_deletion_is_rejected():
    assert validate_append(b"# Changelog\n", b"") is False
