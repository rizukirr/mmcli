# mmcli-dl Command Reference

`mmcli-dl` is a YouTube downloader with built-in format conversion. It takes a
single YouTube URL (video or playlist) and optional flags.

## Usage

```bash
mmcli-dl <url> [--resolution RES] [--format FMT] [--output-dir DIR] [--yes]
mmcli-dl --version
mmcli-dl --help
```

## Arguments

| Argument | Short | Description |
|----------|-------|-------------|
| `url` (positional) | | YouTube video or playlist URL (required). |
| `--resolution` | `-r` | Video resolution, e.g. `720` or `720p`. Ignored for audio formats. Default: highest available. |
| `--format` | `-f` | Output format. An **audio** format (`mp3`, `m4a`, `wav`, `flac`, ...) downloads audio only; a **video** format (`mp4`, `mkv`, `webm`, ...) converts the container. Default: download video in its native format. |
| `--output-dir` | `-o` | Directory to save into. Default: current directory. |
| `--yes` | `-y` | Download without asking first. |
| `--version` | `-v` | Print version and exit. |

Before downloading, mmcli-dl shows the title, channel, duration, quality, size and save location, then asks `Do you want to download it? (y/n)`. Use `--yes` to skip the question. It is also skipped when there is no terminal to answer from, such as in a cron job. For playlists the total size is not shown, because finding it needs a slow lookup for every video.

## Examples

```bash
# Best-quality video into the current directory
mmcli-dl "https://youtube.com/watch?v=..."

# Video at 720p
mmcli-dl "https://youtube.com/watch?v=..." --resolution 720

# Audio only, converted to mp3
mmcli-dl "https://youtube.com/watch?v=..." --format mp3

# Video converted to mkv
mmcli-dl "https://youtube.com/watch?v=..." --format mkv

# Whole playlist as mp3 (saved under <output-dir>/<playlist-title>/)
mmcli-dl "https://youtube.com/playlist?list=..." --format mp3

# Choose an output directory
mmcli-dl "https://youtube.com/watch?v=..." --output-dir ~/Downloads
```

## Behavior notes

- **Playlists** are auto-detected from the URL (`list=`) and downloaded
  concurrently into a subfolder named after the playlist title.
- **Conversion** runs after download and only when the requested format differs
  from the downloaded file's format. `mkv` and `webm` are normally assembled
  directly, without re-encoding. FFmpeg must be installed and on `PATH`.
  It also joins the separate video and audio streams YouTube serves, so every
  video download needs it.
