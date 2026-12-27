import sys
import pytest
from unittest.mock import patch
from app.utils.command_manager import command_manager


def run_with_argv(argv):
    with patch.object(sys, "argv", ["mmcli-dl"] + argv):
        return command_manager()


def test_url_only():
    args = run_with_argv(["https://youtube.com/watch?v=x"])
    assert args.url == "https://youtube.com/watch?v=x"
    assert args.resolution is None
    assert args.format is None
    assert args.output_dir is None


def test_resolution():
    args = run_with_argv(["https://youtu.be/x", "--resolution", "720"])
    assert args.resolution == "720"


def test_format_audio():
    args = run_with_argv(["https://youtu.be/x", "--format", "mp3"])
    assert args.format == "mp3"


def test_output_dir():
    args = run_with_argv(["https://youtu.be/x", "--output-dir", "/tmp/out"])
    assert args.output_dir == "/tmp/out"


def test_short_flags():
    args = run_with_argv(
        ["https://youtu.be/x", "-r", "1080p", "-f", "mkv", "-o", "out/"]
    )
    assert args.resolution == "1080p"
    assert args.format == "mkv"
    assert args.output_dir == "out/"


def test_missing_url_exits():
    with pytest.raises(SystemExit):
        run_with_argv([])


def test_invalid_format_exits():
    with pytest.raises(SystemExit):
        run_with_argv(["https://youtu.be/x", "--format", "exe"])


def test_version_exits_zero():
    with pytest.raises(SystemExit) as exc:
        run_with_argv(["--version"])
    assert exc.value.code == 0


def test_help_format_uses_clean_metavar(capsys):
    """--help shows `--format FORMAT` (clean usage) but lists formats in the body."""
    with pytest.raises(SystemExit) as exc:
        run_with_argv(["--help"])
    assert exc.value.code == 0
    out = capsys.readouterr().out
    assert "FORMAT" in out
    assert "{mp4,mkv" not in out  # no giant choices braces dump in the usage line
    # the supported formats are enumerated in the help body
    assert "mp3" in out and "m4a" in out  # audio
    assert "mkv" in out and "webm" in out  # video


def test_invalid_format_still_rejected_with_metavar():
    """metavar is display-only; choices still validate."""
    with pytest.raises(SystemExit):
        run_with_argv(["https://youtu.be/x", "--format", "exe"])


@pytest.mark.parametrize("value", ["abc", "0", "72 0", "p"])
def test_invalid_resolution_exits(value):
    with pytest.raises(SystemExit):
        run_with_argv(["https://youtu.be/x", "-r", value])
