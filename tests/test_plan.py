"""Pure-Python checks for timing, captions, plan and audio mix helpers."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import config  # noqa: E402
import render as render_mod  # noqa: E402


class TestShots(unittest.TestCase):
    def test_total_frames(self):
        self.assertEqual(config.TOTAL_FRAMES, 1782)
        self.assertEqual(len(config.SHOTS), 22)
        self.assertEqual(config.SHOTS[0]["start_frame"], 0)
        self.assertEqual(config.SHOTS[-1]["end_frame"], config.TOTAL_FRAMES)

    def test_contiguous(self):
        for a, b in zip(config.SHOTS, config.SHOTS[1:]):
            self.assertEqual(a["end_frame"], b["start_frame"], (a["id"], b["id"]))

    def test_shot_at_frame(self):
        for s in config.SHOTS:
            self.assertEqual(config.shot_at_global_frame(s["start_frame"])["id"], s["id"])
            self.assertEqual(config.shot_at_global_frame(s["end_frame"] - 1)["id"], s["id"])
        with self.assertRaises(IndexError):
            config.shot_at_global_frame(config.TOTAL_FRAMES)

    def test_ids_unique_and_builders_present(self):
        ids = [s["id"] for s in config.SHOTS]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(config.SHOT_BY_SLUG), 22)


class TestLines(unittest.TestCase):
    def test_lines_window(self):
        self.assertEqual([l["id"] for l in config.LINES], list(range(1, 29)))
        prev_end = 0.0
        for l in config.LINES:
            self.assertGreater(l["end"], l["start"])
            self.assertLess(l["start"], l["end"])
            self.assertLessEqual(l["end"] - l["start"], 3.2, l["id"])
            self.assertGreaterEqual(l["start"], prev_end - 1e-9, l["id"])
            self.assertLess(l["end"], config.DURATION_S + 1e-6)
            prev_end = l["end"]

    def test_english_only(self):
        for l in config.LINES:
            for ch in l["text"]:
                self.assertLess(ord(ch), 0x250)
            self.assertTrue(l["text"].isascii())

    def test_caption_matches_text(self):
        for l in config.LINES:
            a = " ".join(l["caption"].split())
            b = " ".join(l["text"].split())
            self.assertEqual(a, b, l["id"])


class TestShards(unittest.TestCase):
    def test_shards_cover_all_frames(self):
        for n in (1, 4, 12, 24, 32):
            covered = []
            for i in range(n):
                g0, g1 = render_mod.shard_range(i, n, config.TOTAL_FRAMES)
                covered.extend(range(g0, g1))
            self.assertEqual(covered, list(range(config.TOTAL_FRAMES)), n)

    def test_segments_match_range(self):
        rp = config.render_plan("preview")
        for i in range(6):
            g0, g1 = render_mod.shard_range(i, 6, config.TOTAL_FRAMES)
            segs = render_mod.frame_segments(g0, g1, rp["shots"])
            total = sum(b - a for _, a, b in segs)
            self.assertEqual(total, g1 - g0, i)
            for sid, a, b in segs:
                sh = config.SHOT_BY_ID[sid]
                self.assertGreaterEqual(a, 0)
                self.assertLessEqual(b, sh["frames"])

    def test_plan_json(self):
        plan = render_mod.build_plan(8, "preview")
        self.assertEqual(plan["frame_count"], 1782)
        self.assertEqual(len(plan["shards"]), 8)
        self.assertEqual(sum(s["frames"] for s in plan["shards"]), 1782)


if __name__ == "__main__":
    unittest.main()
