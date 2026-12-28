# Loopdose benchmarks

Small, reproducible test sets for document tools used by AI agents. Each task has a written acceptance rule: a document counts only if every required field comes out exactly right.

| Task | Files | Rule | Accepted / 20 |
| --- | --- | --- | --- |
| [invoices-pdf-v1](evaluation/invoices-pdf-v1) | PDF invoices: 8 digital, 8 scanned, 4 hybrid | invoice number, date and amount exact | Tesseract 20 · text first with OCR fallback 20 · Poppler pdftotext 8 |
| [tables-pdf-v1](evaluation/tables-pdf-v1) | PDF tables: 8 ruled, 8 borderless, 4 multi-line | every cell exact | pdfplumber (lines) 12 · Camelot lattice 12 · pdfplumber (text) 0 · Camelot stream 0 · Tabula 0 |
| [docs-to-text-v1](evaluation/docs-to-text-v1) | 7 DOCX, 7 XLSX, 6 PPTX | ref, date, total and owner found | MarkItDown 13 · LibreOffice 7 · Pandoc 0 |
| [receipts-cord-v1](evaluation/receipts-cord-v1) | 95 real receipt photos (CORD v2 test split) | total exact | Tesseract 27 / 95 (psm 6) · 18 / 95 (psm 4) |

Notes: on real receipt photos Tesseract finds the right total in fewer than a third of cases, against 20 of 20 on the synthetic invoices. No tool reads borderless tables exactly. All three Office converters score 0 on DOCX because they drop Word headers and footers. Pandoc does not open XLSX or PPTX.

## Run it

Requires Python 3.12 and Node 20+.

```bash
sudo apt-get install -y poppler-utils tesseract-ocr tesseract-ocr-eng pandoc libreoffice-writer libreoffice-calc libreoffice-impress
pip install pdfplumber==0.11.10 camelot-py==1.0.9 tabula-py==2.10.0 'markitdown[docx,xlsx,pptx]==0.1.7'
python evaluation/invoices-pdf-v1/run.py --cycle 2026-12-23   # cycle of the published results.json; required
python evaluation/tables-pdf-v1/run.py --cycle 2026-12-23   # cycle of the published results.json; required
python evaluation/docs-to-text-v1/run.py --cycle 2026-12-23   # cycle of the published results.json; required
# real data: download data/test-00000-of-00001-9c204eb3f4e11791.parquet from
# https://huggingface.co/datasets/naver-clova-ix/cord-v2 (234 MB), then
pip install pyarrow
python -I evaluation/receipts-cord-v1/run.py --cycle 2026-12-24 --parquet test-00000-of-00001-9c204eb3f4e11791.parquet
```

Each folder holds the fixtures (and `make_fixtures.py` where they are generated), `manifest.json` with checksums, `contract.json` with the acceptance rule, `run.py`, and `results.json` / `comparison.json` with engine versions and settings. `contract.mjs`, `verify.mjs` and `receipt.mjs` are the verifier and receipt format used to score runs.

## Limits

The first three sets are synthetic and small; receipts-cord-v1 uses real photos from one country. Results do not predict accuracy on your documents. Cost per accepted result counts provider fees only, not compute.

## Live results

https://loopdose.com shows these results with the rest of the capability index, also through an MCP server at https://loopdose.com/mcp. Harder real-world cases are welcome as issues.

## Data credits

receipts-cord-v1 uses CORD v2 by NAVER Clova (Park et al., "CORD: A Consolidated Receipt Dataset for Post-OCR Parsing",
2019), under CC BY 4.0. The images are not copied here; `manifest.json` lists their SHA-256 and the totals used as references.

## Licence

Code (scripts, verifier, receipt format): MIT, see `LICENSE`. Data and results made by Loopdose (generated documents, references, rules, tool outputs and scores): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit "Loopdose" and link to this repository. Third-party data keeps its own licence (see Data credits).
