import pytest
from yt_dlp import YoutubeDL

from app.tools import youtube_downloader as yd


def _pick(options, formats):
    """Run yt-dlp's real format selection over fake formats, offline."""
    info = {
        "id": "x",
        "title": "X",
        "extractor": "youtube",
        "webpage_url": "https://youtu.be/x",
        "formats": [{"url": "https://example.com/f", **f} for f in formats],
    }
    with YoutubeDL({**yd.BASE_OPTIONS, **options, "simulate": True}) as ydl:
        return ydl.process_video_result(info, download=False)["format_id"]


def _video(height, ext="mp4"):
    return {
        "format_id": f"{ext}{height}",
        "ext": ext,
        "height": height,
        "width": height * 16 // 9,
        "vcodec": "av01" if ext == "mp4" else "vp9",
        "acodec": "none",
    }


def _audio(name, ext, abr, language=None, preference=-1):
    return {
        "format_id": name,
        "ext": ext,
        "vcodec": "none",
        "acodec": "mp4a.40.2" if ext == "m4a" else "opus",
        "abr": abr,
        "language": language,
        "language_preference": preference,
    }


FORMATS = [
    _audio("webm-audio", "webm", 160),
    _audio("m4a-audio", "m4a", 128),
    _video(720),
    _video(1080),
    _video(1080, "webm"),
    _video(2160),
]


@pytest.mark.parametrize(
    "resolution, expected",
    [
        (None, "mp42160+m4a-audio"),
        ("1080p", "mp41080+m4a-audio"),
        ("1000p", "mp4720+m4a-audio"),
    ],
)
def test_video_format_selection(resolution, expected):
    assert _pick(yd.video_options(resolution), FORMATS) == expected


def test_original_audio_beats_dub():
    formats = [
        _video(720),
        _audio("original", "webm", 64, "en", 10),
        _audio("dub", "m4a", 256, "id", -10),
    ]
    assert _pick(yd.video_options(None), formats) == "mp4720+original"


def test_audio_prefers_m4a_then_falls_back():
    assert _pick(yd.audio_options(), FORMATS) == "m4a-audio"
    assert _pick(yd.audio_options(), FORMATS[:1]) == "webm-audio"


def test_only_youtube_extractors_are_enabled():
    with YoutubeDL(yd.BASE_OPTIONS) as ydl:
        assert ydl._ies
        assert all(ie.IE_NAME.lower().startswith("youtube") for ie in ydl._ies.values())


@pytest.mark.asyncio
async def test_playlist_failure_does_not_stop_the_rest(monkeypatch):
    entries = [{"url": "bad", "title": "Bad"}, None, {"url": "good", "title": "Good"}]
    monkeypatch.setattr(yd, "fetch_playlist", lambda url: {"entries": entries})

    def fake_download(url, output_path, options, target_format):
        if url == "bad":
            raise RuntimeError("private video")
        return {"success": True, "file_path": "g.mp4", "metadata": {"title": "Good"}}

    monkeypatch.setattr(yd, "_download", fake_download)
    results = await yd.download_playlist_videos("u", "out")
    assert [r["success"] for r in results] == [False, True]
    assert results[0]["metadata"] == {"title": "Bad", "error": "private video"}


@pytest.mark.asyncio
async def test_playlist_handles_duplicates_and_mix_links(monkeypatch):
    calls = []

    def fake_download(url, *args):
        calls.append(url)
        return {"success": True, "file_path": "f.mp4", "metadata": {"title": "T"}}

    monkeypatch.setattr(yd, "_download", fake_download)
    twice = {"entries": [{"url": "a", "title": "A"}, {"url": "a", "title": "A"}]}
    monkeypatch.setattr(yd, "fetch_playlist", lambda url: twice)
    await yd.download_playlist_audios("u", "out")
    mix = {"webpage_url": "b", "title": "B"}
    monkeypatch.setattr(yd, "fetch_playlist", lambda url: mix)
    await yd.download_playlist_audios("u", "out")
    assert calls == ["a", "b"]


@pytest.mark.parametrize(
    "url, valid",
    [
        ("https://youtu.be/jNQXAC9IVRw", True),
        ("https://m.youtube.com/shorts/jNQXAC9IVRw", True),
        ("https://www.youtube.com/@jawed", False),
        ("https://example.com/?youtube.com", False),
    ],
)
def test_single_url_must_be_a_video(url, valid):
    assert yd.validate_youtube_url(url) == {"is_valid": valid, "is_playlist": False}
