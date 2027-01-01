import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from docledger_local import cli


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.src = self.root / "sources"
        self.out = self.root / "output"
        self.src.mkdir()

    def tearDown(self):
        self.temp.cleanup()

    def run_build(self, model=None):
        return cli.run(self.src, self.out, model)

    def test_incremental_integrity_and_provenance(self):
        p = self.src / "тест (1).txt"
        p.write_text("Hello", encoding="utf8")
        m, fail = self.run_build()
        self.assertFalse(fail)
        e = m["entries"][p.name]
        dest = self.out / e["output"]
        self.assertIn("Hello", dest.read_text(encoding="utf-8"))
        self.assertIn(cli.sha(p), dest.read_text(encoding="utf-8"))
        self.assertIn("%20%281%29.txt", dest.read_text(encoding="utf-8"))
        self.assertEqual(cli.verify(self.src, self.out), [])
        m, _ = self.run_build()
        self.assertEqual(m["entries"][p.name]["action"], "cached")
        p.write_text("Updated", encoding="utf8")
        self.assertTrue(cli.verify(self.src, self.out))
        m, fail = self.run_build()
        self.assertFalse(fail)
        self.assertIn("Updated", dest.read_text(encoding="utf-8"))

    def test_modified_output_refused(self):
        (self.src / "x.txt").write_text("original")
        self.run_build()
        dest = self.out / "markdown/x.txt.md"
        dest.write_text("manual changes")
        _, fail = self.run_build()
        self.assertTrue(fail)
        self.assertEqual(dest.read_text(encoding="utf-8"), "manual changes")
        self.assertTrue(cli.verify(self.src, self.out))

    def test_untracked_output_refused(self):
        (self.src / "x.txt").write_text("original")
        dest = self.out / "markdown/x.txt.md"
        dest.parent.mkdir(parents=True)
        dest.write_text("outside content")
        _, fail = self.run_build()
        self.assertTrue(fail)
        self.assertEqual(dest.read_text(encoding="utf-8"), "outside content")

    def test_missing_source_retained_and_reported(self):
        p = self.src / "x.txt"
        p.write_text("test")
        self.run_build()
        p.unlink()
        m, _ = self.run_build()
        self.assertEqual(m["entries"]["x.txt"]["status"], "missing")
        self.assertTrue((self.out / "markdown/x.txt.md").exists())
        self.assertTrue(cli.verify(self.src, self.out))

    def test_duplicate_conversion_work(self):
        for name in ("one.txt", "two.txt"):
            (self.src / name).write_text("same")
        with patch.object(cli, "convert", wraps=cli.convert) as spy:
            m, fail = self.run_build()
            self.assertEqual(spy.call_count, 1)
            self.assertFalse(fail)
        self.assertEqual(len(m["entries"]), 2)

    def test_csv_table(self):
        (self.src / "table.csv").write_text('name,value\n"alpha|beta",5\n')
        self.run_build()
        md = (self.out / "markdown/table.csv.md").read_text(encoding="utf-8")
        self.assertIn("| alpha&#124;beta | 5 |", md)

    def test_image_without_model_flagged(self):
        (self.src / "x.png").write_bytes(b"synthetic placeholder")
        m, _ = self.run_build()
        self.assertEqual(m["entries"]["x.png"]["status"], "needs_review")

    def test_mock_ocr_digest_and_unverified(self):
        (self.src / "scan.png").write_bytes(b"fake image")
        calls = []
        def fake(path, data=None):
            calls.append((path,data))
            if path == "/api/tags":
                return {"models": [{"name": "qwen:9b", "digest": "a" * 64}]}
            if path == "/api/show":
                return {"capabilities": ["vision"]}
            self.assertEqual(data["messages"][0]["images"][0], "ZmFrZSBpbWFnZQ==")
            return {"done": True, "done_reason": "stop", "message": {"content": "Synthetic visual text"}}
        with patch.object(cli, "ollama", side_effect=fake):
            m, fail = self.run_build("qwen:9b")
            self.assertFalse(fail)
            self.assertEqual(m["entries"]["scan.png"]["status"], "needs_review")
            m2, _ = self.run_build("qwen:9b")
            self.assertEqual(m2["entries"]["scan.png"]["action"], "cached")
        self.assertEqual(sum(path == "/api/chat" for path, _ in calls), 1)

    def test_cloud_model_rejected(self):
        with self.assertRaises(ValueError):
            cli.model_identity("qwen:cloud")
        with patch.object(cli, "ollama", side_effect=[{"models":[{"name":"qwen:9b","digest":"a"*64}]}, {"capabilities":["vision"],"remote_model":"external"}]):
            with self.assertRaises(ValueError):
                cli.model_identity("qwen:9b")

    def test_source_output_overlap(self):
        with self.assertRaises(ValueError):
            cli.roots(str(self.src), str(self.src / "out"))

    def test_symlink_output_blocked(self):
        p = self.src / "x.txt"
        p.write_text("sensitive original")
        self.out.mkdir()
        try:
            (self.out / "markdown").symlink_to(self.src, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks unavailable")
        _, fail = self.run_build()
        self.assertTrue(fail)
        self.assertFalse((self.src / "x.txt.md").exists())

    def test_unindexed_file_flagged(self):
        (self.src / "x.txt").write_text("initial")
        self.run_build()
        (self.src / "new.txt").write_text("new")
        self.assertTrue(cli.verify(self.src, self.out))


if __name__ == "__main__":
    unittest.main()
