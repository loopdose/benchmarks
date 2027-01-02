# Reproduce the comparison

Use a fresh checkout of this directory on Linux. For SQL alone, run the statements in queries.sql in a single DuckDB session next to paired.parquet. One row represents one invoice. A true flag means the corresponding parser output matched the synthetic reference under the field rule in contract.json. A missing output fails.

## From images to flags

The reproduction environment used Python 3.12.16, the packages pinned in requirements.txt, Tesseract 5.5.4 from tesserocr with Leptonica 1.87.0 and Node.js. Install DejaVu and Liberation fonts at the paths in fonts.sha256. Place the trained data in lang/. The five non-English recognition files came from tessdata_fast 4.1.0, with English and orientation data from the installed distribution. Check all hashes first. Use a fresh working directory to avoid mixing cached outputs from different builds.

```sh
python -m pip install -r requirements.txt
sha256sum -c fonts.sha256
sha256sum -c lang.sha256
python render.py
sha256sum -c manifest.sha256
python measure.py frozen.jsonl
node paired.mjs
python report.py
```

All documents are generated locally. Allow several GB of space. Use WORKERS to limit the number of simultaneous processes. Keep Python assertions enabled. A digest mismatch means the images or references were not reproduced exactly. The manifest includes per-image hashes. OCR output can vary across platforms. The scoring step rejects missing and duplicated results. The report checks a lossless Parquet round trip, runs the example queries and compares the new flags with the published file.

## What changes between routes

Tesseract reads each full JPEG with its language supplied, LSTM and automatic segmentation (PSM 3). The simple parser and the layout-aware parser receive the same text. Both are deterministic rule sets and share supplier and VAT extraction. The second parser also follows labels across lines, recognizes some columns and tries to separate the final amount from other amounts. Both rules existed before this comparison. The layout rules were informed by earlier work. Neither route knows the generator's bounding boxes or expected answers.

The five required values are the supplier legal name, supplier VAT ID, invoice number, issue date and total after taxes and withholding, before any partial payment. Text, IDs, dates and numbers use the normalization in verify.mjs. A total within 0.01 EUR passes. The strict result requires all five. No runtime, compute cost or manual review cost comparison was measured.

## What the sample covers

Two synthetic generators share a vocabulary and capture model. The first draws from six header layouts with grid or list metadata. It adds customer identifiers, competing dates and variable payment and tax structures. The second produces a compact bill or a statement with a sidebar, a separate numbering scheme, three service lines and integer-cent arithmetic. It replaces every fifth slot. Group differences reflect both layout and content. These 14 structures crossed with six languages and four simulated capture channels yield 336 populated cells with at least 30 cases each. Artificial balance is deliberate. These are one-page synthetic images with Latin scripts and EUR amounts. They do not measure market prevalence, handwritten or multi-page invoices, or performance on unseen real suppliers.

## Quality review

An earlier pilot found text collisions, disappearing fax strokes and simulated stamps over totals. The renderer fits crowded lines, moves stamps away from text and uses a higher-resolution fax simulation. A separate AI visual check on the final version used 100 images, 25 per capture, oversampling compact and sidebar invoices. It used crops located by the generator and transcribed fields before comparing to the key. It matched 497/500 fields and all five on 97/100 images. Two fax fields and one photographed VAT number disagreed. All remain in the data. This checks legibility with known positions. It is neither a human audit nor a third extraction route. The pilot and review cases are not a statistical holdout.

Scripts MIT. Generated data and results CC BY 4.0, Loopdose. Third-party software, fonts and language packs retain their respective licenses.
