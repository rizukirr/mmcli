import asyncio
import signal

import pytest

from app.tools import confirmation as c

INFO = {
    "title": "T",
    "channel": "C",
    "duration": 7743,
    "upload_date": "20250408",
    "view_count": 2466630,
    "resolution": "1920x1080",
    "fps": 60,
    "vcodec": "av01",
    "ext": "mp4",
    "filesize_approx": 2589933271,
}


def test_video_details():
    assert c.video_details(INFO, "/v/T.mp4", None) == {
        "Title": "T",
        "Channel": "C",
        "Duration": "2:09:03",
        "Uploaded": "2025-04-08",
        "Views": "2,466,630",
        "Quality": "1920x1080 at 60 fps",
        "Format": "mp4",
        "Size": "about 2.41GiB",
        "Save to": "/v/T.mp4",
    }


def test_converted_audio_details():
    info = {
        "title": "T",
        "vcodec": "none",
        "abr": 129.4,
        "ext": "m4a",
        "filesize": 1048576,
    }
    details = c.video_details(info, "/v/T.mp3", "mp3")
    assert details["Quality"] == "129 kbps audio"
    assert details["Size"] == "about 1.00MiB (before converting from m4a)"


def test_missing_details_are_left_out(capsys):
    c.print_details(c.video_details({"title": "T", "ext": "mp4"}, "/v/T.mp4", None))
    out = capsys.readouterr().out
    assert "unknown" in out and "None at" not in out
    assert "Views" not in out and "Duration" not in out


def test_playlist_details():
    entries = [{"duration": 60}, {"duration": None}, {"duration": 65}]
    details = c.playlist_details({"title": "P"}, entries, "/v/P", "720p", None)
    assert details["Videos"] == 3
    assert details["Duration"] == "0:02:05"
    assert details["Quality"] == "up to 720p"


@pytest.mark.parametrize(
    "answers, expected", [(["y"], True), (["", "maybe", "YES"], True), (["n"], False)]
)
def test_confirm_repeats_until_answered(monkeypatch, answers, expected):
    monkeypatch.setattr("sys.stdin.isatty", lambda: True, raising=False)
    monkeypatch.setattr("builtins.input", lambda prompt: answers.pop(0))
    assert c.confirm(False) is expected
    assert answers == []


def test_confirm_does_not_ask_with_yes_or_without_a_terminal(monkeypatch):
    monkeypatch.setattr("builtins.input", lambda prompt: pytest.fail("asked"))
    monkeypatch.setattr("sys.stdin.isatty", lambda: True, raising=False)
    assert c.confirm(True)
    monkeypatch.setattr("sys.stdin.isatty", lambda: False, raising=False)
    assert c.confirm(False)


def test_ctrl_c_at_the_question_cancels(monkeypatch):
    async def ask():
        return c.confirm(False)

    monkeypatch.setattr("sys.stdin.isatty", lambda: True, raising=False)
    monkeypatch.setattr(
        "builtins.input", lambda prompt: signal.raise_signal(signal.SIGINT) or "y"
    )
    assert asyncio.run(ask()) is False
