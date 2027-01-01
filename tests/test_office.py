"""Synthetic scanned PDF test; mock OCR service, actual parser/renderer."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from docledger_local import cli


@unittest.skipUnless(importlib.util.find_spec("markitdown"), "office extra not installed")
class PDFTests(unittest.TestCase):
    def test_scanned_pdf_page_ocr(self):
        from PIL import Image, ImageDraw
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "scan.pdf"
            image = Image.new("RGB", (400, 200), "white")
            ImageDraw.Draw(image).text((10, 20), "SYNTHETIC TEXT", fill="black")
            image.save(path, "PDF")
            md, method, status = cli.convert(path, None)
            self.assertEqual(status, "needs_review")
            self.assertIn("1", md)
            with patch.object(cli, "recognize_bytes", return_value="Synthetic OCR result") as fake:
                md, method, status = cli.convert(path, "qwen:9b")
                self.assertEqual(fake.call_count, 1)
                self.assertTrue(fake.call_args.args[0].startswith(b"\xff\xd8"))
            self.assertIn("OCR: page 1", md)
            self.assertIn("Synthetic OCR result", md)
            self.assertEqual(status, "needs_review")
