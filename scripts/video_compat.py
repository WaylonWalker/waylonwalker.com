from __future__ import annotations

import mimetypes
import subprocess
from pathlib import Path


def is_video(file_path: Path) -> bool:
    mime_type = mimetypes.guess_type(file_path.name)[0]
    return bool(mime_type and mime_type.startswith("video/"))


def video_codec(file_path: Path) -> str | None:
    if not is_video(file_path):
        return None

    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=codec_name",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(file_path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip() or None


def transcode_h264(file_path: Path, temp_dir: Path) -> tuple[Path, str | None]:
    if not is_video(file_path):
        return file_path, None

    codec = video_codec(file_path)
    if not codec:
        raise RuntimeError(f"Could not determine video codec for {file_path.name}")
    if codec.lower() == "h264":
        return file_path, codec

    output_path = temp_dir / f"{file_path.stem}-h264.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(file_path),
            "-map",
            "0:v:0",
            "-map",
            "0:a?",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "22",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-movflags",
            "+faststart",
            str(output_path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    output_codec = video_codec(output_path)
    if not output_codec or output_codec.lower() != "h264":
        raise RuntimeError(f"Transcode did not produce H.264 video: {output_path.name}")
    return output_path, codec
