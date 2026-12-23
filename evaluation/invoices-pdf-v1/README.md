# invoices-pdf-v1 · text layer, OCR, or both

20 frozen synthetic PDF invoices (8 digital, 8 scanned, 4 hybrid), first used by the Codex benchmark engine candidate v0.1 and re-run here with the Loopdose Task Contract, verifier and Outcome Receipt.

```sh
python3 run.py --cycle 2026-12-23   # a repeated cycle reuses finished jobs
 # outputs review-only runs/<run hash>/results.json and jobs/
# Published comparison.json, results.json and jobs/ are preserved.
# Do not run score.py for a new run; promotion is a separate reviewed change.
```

Needs Node 22+, Python 3, `pdftotext`, `pdftoppm` (Poppler) and `tesseract` with English data. No network, no paid services.

Result (23 Dec 2026): Poppler 8/20, Tesseract 20/20, text-first-then-OCR strategy 20/20 with about 35% less machine time than OCR alone. Codex measured the same counts on another machine.

Separate execution: Tesseract 5.5.0 accepted 17/20 (85%); `comparison-tesseract-5.5.0.json` preserves the original receipt, runtime identity and per-unit matches. The 5.3.4 result (20/20) remains unchanged. Different machines and rasterizer versions prevent attributing the difference to Tesseract alone. Compute and review costs are not measured.

The optional weekly GitHub Actions workflow produces review-only artifacts. It never writes to the repository or deploys. It requires the owner to set `LOOPDOSE_AUTONOMY_ENABLED=true`; scheduled runs only execute from the default branch and the job is restricted to `main`. No source/version watcher is included.
