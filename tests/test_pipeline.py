import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from studio.scheduler import compute_next_usa_slots, pick_next_topic
from studio.script_gen import generate_video_package, slugify
from studio.video_editor import build_ffmpeg_command
from studio.voice_gen import write_srt_from_scenes
from studio.youtube_uploader import upload_video_to_youtube


class TestUsaYtAutomation(unittest.TestCase):
    def test_slugify(self) -> None:
        self.assertEqual(slugify("3 Credit Card Traps in the USA!"), "3-credit-card-traps-in-the-usa")

    def test_generate_video_package_offline(self) -> None:
        pkg = generate_video_package("Why Americans Love Cashback Cards", niche="finance", video_format="shorts")
        self.assertIn("#Shorts", pkg.title)
        self.assertGreaterEqual(len(pkg.scenes), 4)
        self.assertTrue(pkg.thumbnail_text)
        self.assertIn("Disclaimer", pkg.description)

    def test_pick_next_topic_skips_used(self) -> None:
        first = pick_next_topic("finance", [])
        second = pick_next_topic("finance", [{"topic": first}])
        self.assertNotEqual(first, second)

    def test_compute_next_usa_slots(self) -> None:
        now = datetime(2026, 12, 31, 14, 0, tzinfo=timezone.utc)
        slots = compute_next_usa_slots(["11:00", "17:00"], count=3, usa_tz_name="America/New_York", now_utc=now)
        self.assertEqual(len(slots), 3)
        self.assertTrue(slots[0]["publish_at_utc"].endswith("Z"))
        self.assertIn("IST", slots[0]["ist_local"])

    def test_write_srt_and_ffmpeg_cmd(self) -> None:
        scenes = [
            {"index": 1, "narration": "Hook line", "duration_sec": 4.0},
            {"index": 2, "narration": "Body line", "duration_sec": 6.5},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            srt = write_srt_from_scenes(scenes, Path(tmp) / "captions.srt")
            text = srt.read_text(encoding="utf-8")
            self.assertIn("00:00:00,000 --> 00:00:04,000", text)
            self.assertIn("00:00:04,000 --> 00:00:10,500", text)
            cmd = build_ffmpeg_command(["", ""], scenes, "a.wav", str(srt), Path(tmp) / "out.mp4", "shorts")
            self.assertEqual(cmd[0], "ffmpeg")
            self.assertIn("libx264", cmd)

    def test_uploader_dry_run_safe(self) -> None:
        res = upload_video_to_youtube(
            video_path="",
            title="Test",
            description="Desc",
            tags=["usa"],
            dry_run=True,
        )
        self.assertFalse(res["uploaded"])
        self.assertEqual(res["mode"], "dry-run")
        self.assertEqual(res["payload"]["snippet"]["defaultLanguage"], "en-US")


if __name__ == "__main__":
    unittest.main()
