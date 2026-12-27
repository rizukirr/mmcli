"""Show what is about to be downloaded and ask before starting."""

import signal
import sys
from datetime import datetime, timedelta
from typing import Any

from yt_dlp.utils import format_bytes

from ..utils.media_format import is_audio_format


def _duration(seconds: float | None) -> str | None:
    return str(timedelta(seconds=round(seconds))) if seconds else None


def _quality(info: dict[str, Any]) -> str:
    if info.get("vcodec") == "none":
        return f"{info['abr']:.0f} kbps audio" if info.get("abr") else "audio"
    fps = f" at {info['fps']:.0f} fps" if info.get("fps") else ""
    return f"{info.get('resolution') or 'unknown'}{fps}"


def _size(info: dict[str, Any], will_convert: bool) -> str:
    size = info.get("filesize") or info.get("filesize_approx")
    if not size:
        return "unknown"
    note = f" (before converting from {info['ext']})" if will_convert else ""
    return f"about {format_bytes(size)}{note}"


def video_details(
    info: dict[str, Any], file_path: str, target_format: str | None
) -> dict[str, Any]:
    """Collect the details of one video, for the quality that will be downloaded."""
    uploaded = info.get("upload_date")
    views = info.get("view_count")
    output_format = target_format or info["ext"]
    return {
        "Title": info["title"],
        "Channel": info.get("channel"),
        "Duration": _duration(info.get("duration")),
        "Uploaded": uploaded
        and datetime.strptime(uploaded, "%Y%m%d").date().isoformat(),
        "Views": views and f"{views:,}",
        "Quality": _quality(info),
        "Format": output_format,
        "Size": _size(info, output_format != info["ext"]),
        "Save to": file_path,
    }


def playlist_details(
    playlist: dict[str, Any],
    entries: list[dict[str, Any]],
    output_path: str,
    resolution: str | None,
    target_format: str | None,
) -> dict[str, Any]:
    """Collect playlist details. Sizes would need a slow lookup for every video."""
    audio_only = target_format is not None and is_audio_format(target_format)
    quality = f"up to {resolution}" if resolution else "highest available"
    return {
        "Playlist": playlist["title"],
        "Channel": playlist.get("channel"),
        "Videos": len(entries),
        "Duration": _duration(sum(entry.get("duration") or 0 for entry in entries)),
        "Quality": "audio only" if audio_only else quality,
        "Format": target_format or "mp4",
        "Size": "unknown until each video is looked up",
        "Save to": output_path,
    }


def print_details(details: dict[str, Any]) -> None:
    """Print the details that are known, one per line."""
    print()
    for label, value in details.items():
        if value:
            print(f"  {label + ':':<10} {value}")
    print()


def confirm(assume_yes: bool) -> bool:
    """Ask until the answer is y or n. Without a terminal nobody can answer: go on."""
    if assume_yes or not sys.stdin.isatty():
        return True
    # asyncio.run swallows the first Ctrl+C, which would leave the question waiting.
    previous = signal.signal(signal.SIGINT, signal.default_int_handler)
    try:
        while True:
            answer = input("Do you want to download it? (y/n): ").strip().lower()
            if answer in ("y", "yes"):
                return True
            if answer in ("n", "no"):
                return False
    except (EOFError, KeyboardInterrupt):
        print()
        return False
    finally:
        signal.signal(signal.SIGINT, previous)
