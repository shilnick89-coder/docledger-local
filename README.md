# DocLedger Local (preview v0.1.0)

Build a reviewable Markdown knowledge base from a folder of documents without changing the originals. DocLedger wraps [Microsoft MarkItDown](https://github.com/microsoft/markitdown) for Office/PDF extraction and optionally calls an installed [Ollama vision model](https://docs.ollama.com/capabilities/vision). It is an independent project, not affiliated with Microsoft, Ollama or OpenAI.

## Why another tool?

One-off conversion is easy. Maintaining a folder of frequently changing source documents is harder: Which original produced this Markdown? Did it change? Did the last run silently skip a scan? Did a person edit the generated copy? DocLedger makes that state visible through a JSON manifest and a `verify` command. It avoids re-converting unchanged content and refuses to overwrite a modified/untracked output.

## Quick start

Python 3.10+ (3.12 recommended). Create a virtual environment, activate it (Windows PowerShell: `.\.venv\Scripts\Activate.ps1`; Linux/macOS: `source .venv/bin/activate`), and install this repository:

```sh
python -m venv .venv
python -m pip install ".[office]"
docledger build ./sources ./knowledge
docledger verify ./sources ./knowledge
```

Use separate, non-overlapping folders. For plain UTF-8 text/Markdown, CSV/TSV tables and image placeholders, install with `python -m pip install .` instead.

Optional local OCR (you must have a compatible vision model already installed in Ollama):

```sh
docledger build ./sources ./knowledge --ocr-model qwen3.5:9b-q4_K_M
```

Replace the model name with the actual local tag. The tool checks its digest and vision capability; it will not pull a model or use a paid API. The HTTP client talks only to `127.0.0.1:11434`, with no proxies or redirects. Disable cloud features in the Ollama server and review its own configuration before processing confidential documents. The client cannot guarantee that a separately configured server makes no outbound requests.

## Output

```text
knowledge/
  manifest.json
  markdown/
    notes.txt.md
    subfolder/
      report.pdf.md
```

Each Markdown file contains its source path, SHA-256 hash, extraction method, a link to the original and review status. The manifest records the output hash and conversion options (including OCR model identity). Duplicate content in a build shares extraction work; original paths remain distinct. Removed documents are marked missing; stale copies are retained rather than silently deleted.

- `ok`: extraction returned non-empty text (not a guarantee of exact fidelity).
- `needs_review`: empty text, scanned pages without OCR, image placeholders or any OCR output.
- `error`: input could not be converted safely.
- `missing`: a previously indexed source no longer exists.

`verify` checks integrity and coverage, **not semantic correctness**. It exits nonzero for missing/changed/unindexed inputs, altered outputs and extraction errors. The manifest is not a signed audit log. Review flagged outputs against the originals. Move an intentionally edited generated Markdown file out of the output tree before rebuilding; keep the source separately.

## Scope and safety

- Supported: UTF-8 TXT/MD/CSV/TSV; DOCX/XLSX/PPTX/PDF with the office extra; PNG/JPEG/WebP. Other files and hidden directories are skipped.
- PDF OCR: pages without an extractable text layer, up to 30 per file, explicitly labelled and appended to the extracted document. Images embedded in Office docs and text-layer-plus-image PDF pages are not yet independently OCR'd. OCR cannot guarantee correct numbers, layout or visual interpretations.
- The converter uses MarkItDown's local file method with plugins disabled. Do not process untrusted malicious documents without OS isolation. Extracted text can contain prompt injections; do not treat it as instructions.
- Limits: 64 MiB per input, 12 MiB per OCR image, 4,096 generated tokens per OCR call. A truncated OCR result becomes an error, not a false success. No server is started by this utility.
- Do not run two builds on the same output directory concurrently. Keep the corpus and manifest private if input paths or content are private. The generated files and local model weights are not part of this repository.
- Version 0.1.0 is a release candidate. Linux and Windows smoke tests passed; two synthetic Windows OCR fixtures matched their text. This does not establish macOS support, general OCR accuracy, or production readiness.

## Tests

```sh
python -m unittest discover -s tests -v
```

Core unit tests use synthetic inputs. Office smoke tests require the office extra; OCR tests mock Ollama instead of pretending a real model was run. See TESTING.md.

## Roadmap

- Test real vision model on Windows; compare against a small synthetic scanned-text corpus.
- Add a reviewed provenance/quality report for images within Office docs.
- Add optional permanent content-addressed cache and reproducible dependency lock.
- Publish honest performance measurements only after real test data is collected.

Contributions and reproducible issues are welcome. Please never attach private source documents or account secrets.
