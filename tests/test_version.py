"""Basic tests to verify the project setup."""

from auto_coding_agent import __version__


def test_version_is_string():
    """Verify version is a proper string."""
    assert isinstance(__version__, str)
    assert __version__ == "0.1.0"


def test_version_format():
    """Verify version follows semver format."""
    parts = __version__.split(".")
    assert len(parts) == 3
    assert all(part.isdigit() for part in parts)
