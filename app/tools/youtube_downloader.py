import asyncio
from functools import lru_cache
from pathlib import Path
from typing import Any

from yt_dlp import YoutubeDL
from yt_dlp.extractor.youtube import YoutubeIE

BASE_OPTIONS = {
    "quiet": True,
    # YouTube only: without this, yt-dlp would fetch any URL it is handed.
    "allowed_extractors": ["youtube.*"],
    # YouTube needs a JavaScript runtime. Both of these run its code sandboxed.
    "js_runtimes": {"deno": {}, "node": {}},
}


@lru_cache
def fetch_playlist(url: str) -> dict[str, Any]:
    """Fetch playlist title and entries without resolving each video."""
    options = {**BASE_OPTIONS, "extract_flat": "in_playlist"}
    with YoutubeDL(options) as ydl:
        return ydl.extract_info(url, download=False)


def playlist_entries(playlist: dict[str, Any]) -> list[dict[str, Any]]:
    """List the videos to download, each one once."""
    # A Mix link resolves to its single video, which has no entries.
    found = playlist.get("entries") or [{**playlist, "url": playlist["webpage_url"]}]
    # Keyed by URL, so a video listed twice is not written by two threads at once.
    return list({entry["url"]: entry for entry in found if entry}.values())


def video_options(
    resolution: str | None, target_format: str | None = None
) -> dict[str, Any]:
    """Best video plus audio, at most the given resolution when possible.

    mkv and webm are assembled directly, without re-encoding. Every other target
    starts from an mp4.
    """
    container = target_format if target_format in ("mkv", "webm") else "mp4"
    ext = "ext:webm:webm" if container == "webm" else "ext:mp4:m4a"
    res = f"res:{int(resolution.removesuffix('p'))}" if resolution else "res"
    return {
        "format": "bestvideo+bestaudio/best",
        # lang first, so a dubbed track never outranks the original audio.
        "format_sort": ["lang", res, "fps", ext],
        # mp4 is the fallback when the streams do not fit in a webm.
        "merge_output_format": "webm/mp4" if container == "webm" else container,
        # The height keeps -r 720 and -r 1080 downloads of one video apart.
        "outtmpl": "%(title).200B [%(id)s] %(height)sp.%(ext)s",
    }


def audio_options() -> dict[str, Any]:
    """Best m4a audio, or the best audio in any container."""
    return {
        "format": "bestaudio[ext=m4a]/bestaudio/best",
        "outtmpl": "%(title).200B [%(id)s].%(ext)s",
    }


def _prepare(
    url: str, output_path: str, options: dict[str, Any], target_format: str | None
) -> dict[str, Any]:
    """Look up one video and where its final file goes, without downloading."""
    options = {
        **BASE_OPTIONS,
        "noplaylist": True,
        "paths": {"home": output_path},
        **options,
    }
    with YoutubeDL(options) as ydl:
        info = ydl.extract_info(url, download=False)
        final = Path(ydl.prepare_filename(info))
    if target_format:
        final = final.with_suffix(f".{target_format}")
    return {"info": info, "options": options, "file_path": str(final)}


def _download_prepared(prepared: dict[str, Any]) -> dict[str, Any]:
    """Download a prepared video, unless an earlier run already finished it."""
    info, file_path = prepared["info"], prepared["file_path"]
    if Path(file_path).exists():
        print(f"Already downloaded: {file_path}")
    else:
        with YoutubeDL(prepared["options"]) as ydl:
            info = ydl.process_ie_result(info, download=True)
        file_path = info["requested_downloads"][0]["filepath"]
    return {
        "success": True,
        "file_path": file_path,
        "metadata": {"title": info["title"]},
    }


def _download(
    url: str, output_path: str, options: dict[str, Any], target_format: str | None
) -> dict[str, Any]:
    """Look up and download one video."""
    return _download_prepared(_prepare(url, output_path, options, target_format))


async def prepare_single(
    url: str,
    output_path: str,
    audio_only: bool,
    resolution: str | None = None,
    target_format: str | None = None,
) -> dict[str, Any]:
    """Look up a single YouTube video asynchronously."""
    options = (
        audio_options() if audio_only else video_options(resolution, target_format)
    )
    return await asyncio.to_thread(_prepare, url, output_path, options, target_format)


async def download_prepared(prepared: dict[str, Any]) -> dict[str, Any]:
    """Download a looked up video asynchronously."""
    return await asyncio.to_thread(_download_prepared, prepared)


async def _download_playlist(
    url: str,
    output_path: str,
    options: dict[str, Any],
    target_format: str | None,
    max_concurrent: int,
) -> list[dict[str, Any]]:
    """Download every playlist entry, turning a failed one into a failed result."""
    playlist = await asyncio.to_thread(fetch_playlist, url)
    entries = playlist_entries(playlist)
    semaphore = asyncio.Semaphore(max_concurrent)

    async def download_entry(index: int, entry: dict[str, Any]) -> dict[str, Any]:
        title = entry.get("title") or entry["url"]
        async with semaphore:
            print(f"[{index}/{len(entries)}] Downloading: {title}")
            try:
                result = await asyncio.to_thread(
                    _download, entry["url"], output_path, options, target_format
                )
            except Exception as e:  # noqa: BLE001
                print(f"[FAIL] Error downloading {title}: {e}")
                return {
                    "success": False,
                    "file_path": None,
                    "metadata": {"title": title, "error": str(e)},
                }
            print(f"[OK] Successfully downloaded {title}")
            return result

    return await asyncio.gather(
        *(download_entry(index, entry) for index, entry in enumerate(entries, 1))
    )


async def download_playlist_videos(
    url: str,
    output_path: str,
    resolution: str | None = None,
    target_format: str | None = None,
    max_concurrent: int = 3,
) -> list[dict[str, Any]]:
    """Download all videos from YouTube playlist asynchronously."""
    return await _download_playlist(
        url,
        output_path,
        video_options(resolution, target_format),
        target_format,
        max_concurrent,
    )


async def download_playlist_audios(
    url: str,
    output_path: str,
    target_format: str | None = None,
    max_concurrent: int = 3,
) -> list[dict[str, Any]]:
    """Download all audios from YouTube playlist asynchronously."""
    return await _download_playlist(
        url, output_path, audio_options(), target_format, max_concurrent
    )


def is_video_url(url: str) -> bool:
    """Check if URL is a single YouTube video, not a channel or another page."""
    return YoutubeIE.suitable(url)


def is_playlist_url(url: str) -> bool:
    """Check if URL is a playlist URL."""
    return "list=" in url


def validate_youtube_url(url: str) -> dict[str, bool]:
    """Validate YouTube URL and determine type."""
    is_playlist = is_playlist_url(url)
    return {"is_valid": is_playlist or is_video_url(url), "is_playlist": is_playlist}
