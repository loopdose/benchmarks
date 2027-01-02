# Loopdose benchmarks for document extraction

Compare open-source OCR, PDF table extraction and Office converters on fixed test sets. The published results include failures. You can inspect them on GitHub without installing tools or uploading documents.

## When the invoice total is right, what else can go wrong?

On [20,000 synthetic invoices in six languages](evaluation/invoices-multilingual-20k/), the layout-aware parser matched 14,920 totals. Only 1,790 invoices passed all five fields. The comparison uses two parsers reading identical Tesseract text. Both missed every Portuguese supplier because of a shared rule limitation. [Download the paired Parquet table](evaluation/invoices-multilingual-20k/paired.parquet) or [run five DuckDB queries](evaluation/invoices-multilingual-20k/queries.sql). The historical PDF test below uses a different contract.

## PDF invoice OCR benchmark

**Should you always OCR every invoice?** On the same 20 synthetic PDFs, the text-first strategy matched the OCR-only result for invoice totals while taking about 35% less processing time. This comparison covers one template on one machine. Time saved does not establish money saved.

| Invoice extraction method | Correct totals | Invoice number, date and total all correct | Recorded time |
| --- | ---: | ---: | ---: |
| Poppler `pdftotext` 24.02.0 | 8/20 | 8/20 | 0.23 s |
| Tesseract OCR 5.3.4 | 20/20 | 20/20 | 8.22 s |
| Text first, then OCR fallback on 12 files | 20/20 | 20/20 | 5.31 s |

**Would the faster route cost less for your invoices?** [Calculate cost per correct invoice with the Loopdose SDK](https://github.com/loopdose/loopdose/blob/main/README.md#check-your-own-runs). The local command compares two saved JSON batches, checks that the invoice IDs and references match, and flags missing costs such as human review. No installation or document upload required.

The [ground truth](evaluation/invoices-pdf-v1/manifest.json) covers 8 digital, 8 scanned and 4 hybrid PDF invoices. The shared parser uses an exact match for the gross total. Omissions fail. The [original comparison](evaluation/invoices-pdf-v1/comparison.json) gives results by field and document type. A populated but incorrect field may not trigger the fallback.

### Recheck a different version or acceptance rule

The [per-invoice results for Tesseract 5.5.0](https://github.com/loopdose/benchmarks/blob/main/evaluation/invoices-pdf-v1/comparison-tesseract-5.5.0.json) show why the field choice matters. For the total alone, 20/20 passed. Requiring reference, date and amount together gave 17/20 (85%). All three failures were reference errors. Machines and rasterizers differed across runs, so a change cannot be attributed to the OCR version alone.

To reproduce the decision, count entries in `candidates[0].items` for which all required flags in `fields` are true. Divide by the full sample size. At a 90% threshold, at least 18 must pass. For a review, this note preserves the data even if the default branch changes.

> Recheck Tesseract 5.5.0 on the same 20 synthetic PDF invoices. Require 18 exact matches, counting missing fields as failures. Check the gross total alone, then require invoice number, date and total together. Compute and review costs are unknown.
>
> https://github.com/loopdose/benchmarks/blob/bb961bc204a817f2a89cf5fdabdabac138cd89dc/evaluation/invoices-pdf-v1/comparison-tesseract-5.5.0.json

If a real decision used this check, the operator can optionally [describe its reuse on GitHub](https://github.com/loopdose/loopdose/issues/new?template=reuse.md) or reply to the original thread. State whether another team passed it on and what you checked in general terms. GitHub displays your username and message publicly. Leave out private data, documents, results and identifiers. Never post automatically or for a test.

**Cost per correct invoice.** Divide total spend including failures, retries, compute, setup and human review by accepted invoices. Zero provider fees leave full cost unknown. The [worked cost comparison](https://github.com/loopdose/loopdose/blob/main/docs/invoice-ocr-cost-per-correct-result.md) shows how a review estimate changes a decision. For your own data, the [local evaluation recipe](https://github.com/loopdose/loopdose/blob/main/skills/loopdose/SKILL.md) compares two runs on the same reviewed sample.

## Test sets and scoring rules

Each document counts only if it meets the whole rule in its row. The invoice row uses the original run.

| Task | Files | Rule | Accepted / attempted |
| --- | --- | --- | --- |
| [invoices-pdf-v1](evaluation/invoices-pdf-v1) | PDF invoices: 8 digital, 8 scanned, 4 hybrid | invoice number, date and amount exact | Tesseract 5.3.4 20/20 · text first with OCR fallback 20/20 · Poppler pdftotext 8/20 |
| [tables-pdf-v1](evaluation/tables-pdf-v1) | PDF tables: 8 ruled, 8 borderless, 4 multi-line | every cell exact | pdfplumber (lines) 12/20 · Camelot lattice 12/20 · pdfplumber (text) 0/20 · Camelot stream 0/20 · Tabula 0/20 |
| [docs-to-text-v1](evaluation/docs-to-text-v1) | 7 DOCX, 7 XLSX, 6 PPTX | ref, date, total and owner found | MarkItDown 13/20 · LibreOffice 7/20 · Pandoc 0/20 |
| [receipts-cord-v1](evaluation/receipts-cord-v1) | 95 real receipt photos (CORD v2 test split) | total exact | Tesseract 27/95 (psm 6) · 18/95 (psm 4) |

Notes: on real receipt photos Tesseract finds the right total in fewer than a third of cases, against 20 of 20 on the synthetic invoices. None of these methods read a borderless table exactly in this test. All three Office converters score 0 on DOCX because they drop Word headers and footers. Pandoc does not open XLSX or PPTX.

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

Browse the [Loopdose results table on Hugging Face](https://huggingface.co/datasets/Loopdose/document-tool-benchmarks) to compare acceptance rules, tool versions and scores. For a rerun of the 20-invoice sample, [share your rule, environment and accepted count in the dataset discussion](https://huggingface.co/datasets/Loopdose/document-tool-benchmarks/discussions/1).

https://loopdose.com shows these results with the rest of the capability index, also through an MCP server at https://loopdose.com/mcp. Harder real-world cases are welcome as issues.

## Data credits

receipts-cord-v1 uses CORD v2 by NAVER Clova (Park et al., "CORD: A Consolidated Receipt Dataset for Post-OCR Parsing",
2019), under CC BY 4.0. The images are not copied here; `manifest.json` lists their SHA-256 and the totals used as references.

## Licence

Code (scripts, verifier, receipt format): MIT, see `LICENSE`. Data and results made by Loopdose (generated documents, references, rules, tool outputs and scores): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit "Loopdose" and link to this repository. Third-party data keeps its own licence (see Data credits).
