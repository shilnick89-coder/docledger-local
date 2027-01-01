# Test evidence — 2027-01-01

Release candidate v0.1.0 was built and installed as a wheel on Linux Python 3.12.16 with MarkItDown 0.1.8 and its PDF/Office extras.

- 13/13 unittest tests passed, including cache invalidation, SHA verification, edited/untracked output refusal, source removal, duplicate extraction, CSV table, optional OCR status, mocked model digest and cloud rejection, path overlap, symlink protection and real scanned PDF rendering (mock OCR).
- Six independent synthetic inputs: DOCX, XLSX, PPTX, text-layer PDF, image-only PDF and PNG. Four document conversions passed marker checks; the two scanned/image cases were correctly flagged for review without an OCR model.
- A repeat run cached all six inputs; `verify` reported no issues. `pip check` reported no broken requirements.
- The Linux tests did not perform real Ollama inference. See the separate Windows real-OCR smoke test below. macOS, mixed page OCR, large document performance and full adversarial input security are not yet established.

To reproduce core tests: `python -m pip install ".[office]"` then `python -m unittest discover -s tests -v`.

Actual OCR verification must use a known, locally installed vision model and synthetic/public-domain ground-truth text. Do not publish private source filenames, outputs, or test documents from personal projects.

## Windows real OCR smoke test (2027-01-01)

- Windows 11 / Python 3.14.11, existing MarkItDown 0.1.10, Pillow and PyMuPDF. First cross-platform suite exposed a test-only implicit encoding bug; seven reads were changed to explicit UTF-8. Re-run: 13/13 tests, 0.910 s.
- Real Ollama 9B Qwen vision, CPU-only configured local alias, digest f88acf2942758e4682f017dfd8033fb7f702f2ac5bf905f22b1d46c470d5185f, 8192 context, four CPU threads. Two synthetic fixtures: PNG and image-only PDF, separate English and Russian lines and numeric strings. All eight expected text markers matched exactly in extracted Markdown; real processing 90.84 s; both outputs appropriately marked needs_review, no claim of semantic verification by the CLI.
- Verify returned ok=true, zero issues; the next identical build returned cached=2. Original SHA-256 values remained unchanged. No GPU inference or cloud model was used. This is a two-fixture smoke test, not a general accuracy benchmark.
