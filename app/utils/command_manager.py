import argparse
import re

from .constants import APP_VERSION
from .media_format import all_formats, audio_formats, video_formats


def resolution(value: str) -> str:
    """Validate a resolution such as 720 or 720p."""
    if not re.fullmatch(r"[1-9][0-9]*p?", value):
        raise argparse.ArgumentTypeError(f"{value!r} is not like 720 or 720p")
    return value


def command_manager():
    epilog_text = """
    Examples:
        mmcli-dl "https://youtube.com/watch?v=..."                      # best-quality video
        mmcli-dl "https://youtube.com/watch?v=..." --resolution 720     # video at 720p
        mmcli-dl "https://youtube.com/watch?v=..." --format mp3         # audio only, as mp3
        mmcli-dl "https://youtube.com/watch?v=..." --format mkv         # video as mkv
        mmcli-dl "https://youtube.com/playlist?list=..." --format mp3   # whole playlist as mp3
        mmcli-dl "<url>" --output-dir ~/Downloads                       # choose a directory
        mmcli-dl "<url>" --yes                                          # do not ask first
    """
    parser = argparse.ArgumentParser(
        prog="mmcli-dl",
        description="YouTube downloader with format conversion",
        epilog=epilog_text,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--version", "-v", action="version", version=f"mmcli-dl {APP_VERSION}"
    )
    parser.add_argument("url", help="YouTube video or playlist URL")
    parser.add_argument(
        "--resolution",
        "-r",
        type=resolution,
        help="Video resolution, e.g. 720 or 720p (ignored for audio formats)",
    )
    video_aliases = ", ".join(f["alias"] for f in video_formats)
    audio_aliases = ", ".join(f["alias"] for f in audio_formats)
    parser.add_argument(
        "--format",
        "-f",
        choices=[f["alias"] for f in all_formats],
        metavar="FORMAT",
        help=(
            "Output format. Audio formats download audio only "
            f"({audio_aliases}); video formats convert the container "
            f"({video_aliases})."
        ),
    )
    parser.add_argument(
        "--output-dir",
        "-o",
        dest="output_dir",
        help="Output directory (default: current directory)",
    )

    parser.add_argument(
        "--yes",
        "-y",
        action="store_true",
        help="Download without asking first",
    )

    return parser.parse_args()
