# Which decision are you making?

The unit is one complete document. Each row has its own acceptance rule. Counts are passes on the fixed sample. A route can lead its group and still miss your minimum.

| Study and rule | Published counts | Inspect |
| --- | --- | --- |
| [20,000 synthetic invoices](evaluation/invoices-multilingual-20k/) · five fields | Simple 1,370 · layout-aware 1,790 | [Paired flags](evaluation/invoices-multilingual-20k/paired.parquet) · [SQL results](evaluation/invoices-multilingual-20k/results.txt) |
| [20 PDF invoices](evaluation/invoices-pdf-v1/) · reference, date and amount | Poppler 8 · OCR 20 · text with OCR fallback 20 | [Original](evaluation/invoices-pdf-v1/results.json) · [Separate OCR run, 17](evaluation/invoices-pdf-v1/comparison-tesseract-5.5.0.json) |
| [20 PDF tables](evaluation/tables-pdf-v1/) · entire table | pdfplumber lines 12, text 0 · Camelot lattice 12, stream 0 · Tabula 0 | [Settings and counts](evaluation/tables-pdf-v1/results.json) |
| [20 Office files](evaluation/docs-to-text-v1/) · four facts | MarkItDown 13 · LibreOffice 7 · Pandoc 0 | [Settings and counts](evaluation/docs-to-text-v1/results.json) |
| [95 CORD receipts](evaluation/receipts-cord-v1/) · annotated total | Single block 27 · single column 18 | [Per-receipt matches](evaluation/receipts-cord-v1/results.json) |

## What should change a decision?

- **Change of input mix.** Compare gains and losses by language before changing parsers. [Query the strata](queries/).
- **Fallback.** Two extractors scored 12/20 on tables. The same twelve passed. Even perfect routing between their whole outputs adds zero passes. [Calculate the overlap](examples/fallback.py).
- **Change of environment.** The 17/20 run matched all amounts. Its three reference errors matter if you reconcile invoices by number. [Pinned evidence](https://github.com/loopdose/benchmarks/blob/bb961bc204a817f2a89cf5fdabdabac138cd89dc/evaluation/invoices-pdf-v1/comparison-tesseract-5.5.0.json).

[Methods](METHODOLOGY.md) · [Machine-readable catalog](benchmarks.json) · [Reproduce](QUICKSTART.md) · [Home](README.md)
