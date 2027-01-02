# From a checkout to a decision

Use a fresh checkout. Run commands from the repository root. The first two examples use only standard libraries.

```sh
git clone https://github.com/loopdose/benchmarks.git
cd benchmarks
git rev-parse HEAD
node examples/decision.mjs
node examples/decision.mjs --minimum 0.80
python examples/fallback.py
```

With Node.js 22 and Python 3.12, expect `router-b`, then `router-a` on fictional tickets. On measured PDF tables expect `only_alternate` equal to 0. Keep the printed revision with your results.

## Verify the published evidence without OCR

```sh
python -m venv ../bench-venv
. ../bench-venv/bin/activate
python -m pip install duckdb==2.0.1
python queries/run.py
python scripts/check.py
```

[Read the SQL](queries/) for the expected answers. For a live check of links, the public viewer and mirrored data, run `python scripts/check_online.py` with curl installed. This sends public requests. The offline checks need no keys or account.

## Repeat extraction separately

For the large study follow the [pinned rendering and OCR procedure](evaluation/invoices-multilingual-20k/method.md) in a disposable copy. The SQL above only reads the published flags.

For the smaller studies on Debian or Ubuntu, install the tools you need. Distribution versions vary. Use each study's `results.json` for the recorded environment.

```sh
sudo apt-get install poppler-utils tesseract-ocr tesseract-ocr-eng pandoc libreoffice-writer libreoffice-calc libreoffice-impress default-jre-headless
python -m pip install pdfplumber==0.11.10 camelot-py==1.0.9 tabula-py==2.10.0 'markitdown[docx,xlsx,pptx]==0.1.7'
python evaluation/invoices-pdf-v1/run.py --cycle 2026-12-23
python evaluation/tables-pdf-v1/run.py --cycle 2026-12-23
python evaluation/docs-to-text-v1/run.py --cycle 2026-12-23
```

For [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2), review the source licence and download `data/test-00000-of-00001-9c204eb3f4e11791.parquet` outside Git. Keep the source images local.

```sh
python -m pip install pyarrow
python -I evaluation/receipts-cord-v1/run.py --cycle 2026-12-24 --parquet ../test-00000-of-00001-9c204eb3f4e11791.parquet
```

Inspect the new `runs/` directory inside the study. Use a fresh checkout to avoid reusing cached jobs. Investigate conversion errors before interpreting zero scores. [Report a replication](CONTRIBUTING.md).

## Use your own task

Start with reviewed references and two saved outputs. Follow the [local SDK recipe](https://github.com/loopdose/loopdose/blob/main/skills/loopdose/SKILL.md) and record costs on both sides. [Agent instructions](AGENTS.md) · [Home](README.md)
