"""Tests for browser-compatible video upload preparation."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import import_keebrun_shots  # noqa: E402
import video_compat  # noqa: E402


class VideoCompatibilityTests(unittest.TestCase):
    def test_non_video_is_unchanged(self):
        source = Path("screenshot.png")
        with tempfile.TemporaryDirectory() as temp_dir:
            prepared, codec = video_compat.transcode_h264(source, Path(temp_dir))

        self.assertEqual(prepared, source)
        self.assertIsNone(codec)

    def test_h264_video_is_not_reencoded(self):
        source = Path("clip.mp4")
        with patch.object(video_compat, "video_codec", return_value="h264"):
            with tempfile.TemporaryDirectory() as temp_dir:
                prepared, codec = video_compat.transcode_h264(source, Path(temp_dir))

        self.assertEqual(prepared, source)
        self.assertEqual(codec, "h264")

    def test_other_video_codecs_are_converted_and_verified(self):
        source = Path("clip.mp4")

        def fake_ffmpeg(args, **kwargs):
            Path(args[-1]).touch()

        with (
            patch.object(video_compat, "video_codec", side_effect=["hevc", "h264"]),
            patch.object(video_compat.subprocess, "run", side_effect=fake_ffmpeg) as run,
            tempfile.TemporaryDirectory() as temp_dir,
        ):
            prepared, codec = video_compat.transcode_h264(source, Path(temp_dir))
            self.assertTrue(prepared.is_file())

        self.assertEqual(prepared.name, "clip-h264.mp4")
        self.assertEqual(codec, "hevc")
        self.assertEqual(run.call_args.args[0][0], "ffmpeg")

    def test_unidentified_video_codec_fails_closed(self):
        source = Path("clip.mp4")
        with patch.object(video_compat, "video_codec", return_value=None):
            with tempfile.TemporaryDirectory() as temp_dir:
                with self.assertRaisesRegex(RuntimeError, "Could not determine"):
                    video_compat.transcode_h264(source, Path(temp_dir))

    def test_keebrun_transcoding_is_on_by_default_and_can_be_disabled(self):
        with patch("sys.argv", ["import_keebrun_shots.py"]):
            self.assertTrue(import_keebrun_shots.parse_args().transcode_h264)
        with patch("sys.argv", ["import_keebrun_shots.py", "--no-transcode-h264"]):
            self.assertFalse(import_keebrun_shots.parse_args().transcode_h264)


if __name__ == "__main__":
    unittest.main()
