"""NFR-005 / TQ-004: input validation for every kind of reference and parameter."""

import pytest

from ytmcp.errors import InvalidInputError
from ytmcp.validation import (
    normalize_language,
    parse_channel_ref,
    parse_video_id,
    sanitize_text,
    validate_int,
    validate_language,
    validate_topic,
)


@pytest.mark.parametrize("ref", [
    "pyAcadem002",
    "https://www.youtube.com/watch?v=pyAcadem002",
    "https://youtube.com/watch?v=pyAcadem002&t=30s",
    "youtube.com/watch?v=pyAcadem002",
    "https://youtu.be/pyAcadem002",
    "https://www.youtube.com/shorts/pyAcadem002",
    "https://m.youtube.com/embed/pyAcadem002",
    "  pyAcadem002  ",
])
def test_video_refs_accepted(ref):
    assert parse_video_id(ref) == "pyAcadem002"


@pytest.mark.parametrize("ref", [
    "", "   ", "short", "toolongvideoid123", "https://evil.example.com/watch?v=pyAcadem002",
    "https://www.youtube.com/watch?v=bad", "https://www.youtube.com/channel/abc", "x" * 500,
    "pyAcadem00!", None, 12345,
])
def test_malformed_video_refs_rejected(ref):
    with pytest.raises(InvalidInputError):
        parse_video_id(ref)


@pytest.mark.parametrize("ref, expected", [
    ("UCPythonAcademy000000000", ("id", "UCPythonAcademy000000000")),
    ("@pythonacademy", ("handle", "@pythonacademy")),
    ("https://www.youtube.com/@pythonacademy", ("handle", "@pythonacademy")),
    ("https://www.youtube.com/channel/UCPythonAcademy000000000", ("id", "UCPythonAcademy000000000")),
])
def test_channel_refs_accepted(ref, expected):
    assert parse_channel_ref(ref) == expected


@pytest.mark.parametrize("ref", ["pythonacademy", "@a", "UCshort", "https://example.com/@pythonacademy", ""])
def test_malformed_channel_refs_rejected(ref):
    with pytest.raises(InvalidInputError):
        parse_channel_ref(ref)


def test_language_validation():
    assert validate_language("en") == "en"
    assert validate_language("en-US") == "en"
    assert validate_language("") is None
    assert validate_language(None) is None
    assert normalize_language("not a code!") is None
    with pytest.raises(InvalidInputError):
        validate_language("english please")


def test_topic_validation():
    assert validate_topic("  linear   algebra ") == "linear algebra"
    for bad in ["", "a", "x" * 101, 42]:
        with pytest.raises(InvalidInputError):
            validate_topic(bad)


def test_int_bounds():
    assert validate_int(5, "k", 1, 20) == 5
    for bad in [0, 21, True, "5", 2.5]:
        with pytest.raises(InvalidInputError):
            validate_int(bad, "k", 1, 20)


def test_sanitize_removes_control_chars_and_truncates():
    assert sanitize_text("a\x00b\n\tc", 50) == "a b c"
    assert sanitize_text("x" * 20, 10) == "x" * 9 + "…"
    assert sanitize_text(None, 10) == ""
