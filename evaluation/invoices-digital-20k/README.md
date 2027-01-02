# 20,000 digital invoices, two extraction paths

Each of 20,000 synthetic one-page PDFs was generated in memory and processed twice. PyMuPDF read the embedded text. Tesseract 5.5.4 read a 180 dpi grayscale rendering of the entire page (English, LSTM, PSM 6). Both used the same parser for invoice reference, ISO date and gross amount in EUR. Each field must appear exactly once in the specified format. All three values must match the generated reference exactly. Each PDF counts once per route.

The four templates have 5,000 invoices each. They vary font, alignment and field order. Every reference and PDF hash is unique. The files are clean, compact, English-language invoices with a single service line. There is no scan noise, handwriting, model training or paid API. This tests repeatability under controlled conditions. It cannot establish accuracy on unseen layouts or real supplier documents. Compute and review costs were not measured. Keep this release separate from the 20 mixed PDFs in invoices-pdf-v1.

## Reproduce locally

Use Linux with Python 3.12.16 and the Tesseract English trained data (SHA-256 `7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2`). Set TESSDATA to the directory containing eng.traineddata. The published run used eight processes and one OpenMP thread each. The tesserocr wheel supplied Tesseract 5.5.4 and Leptonica 1.87.0. Versions and rendering can affect results.

```sh
python -m pip install -r requirements.txt
python run.py
python export.py
```

The runner writes local per-field outputs, references and hashes to items.jsonl. The exporter regenerates each PDF, checks its hash and recomputes pass flags. The CSV has one row per invoice, with the three reference fields and binary flags (1 means pass). To inspect a single PDF locally, use `python -c "from run import invoice; open('sample.pdf','wb').write(invoice(0)[0])"`. IDs run from 0 to 19999.

## Check the result in DuckDB

```sql
SELECT layout, count(*) AS invoices, sum(text_pass) AS text_ok,
       sum(ocr_pass) AS ocr_ok, sum(ocr_total_pass - ocr_pass) AS total_only
FROM read_csv_auto('invoices-20k.csv')
GROUP BY layout ORDER BY layout;
```

Data and references © Loopdose, CC BY 4.0. Loopdose scripts under MIT. Third-party dependencies retain their own licenses.

## Observed run, 2027-01-02

Both paths passed 20,000/20,000. In each layout both scored 5,000/5,000. No invoice passed the OCR amount check while failing the full contract. A perfect score on this regular input is a ceiling effect. Increasing volume did not add layout diversity or prove either route superior.

- CSV SHA-256: `83c8564a2d4cb1eb5c9bdd29735d55f49439ea627534bee04f39817ca482effe`
- SHA-256 of all 20,000 PDF SHA-256 digests in ID order (lowercase hexadecimal, concatenated without separators): `5400e834fc429c2d77db1cccb38b5790b2421be127fb3e5569f3fbb863155dde`
