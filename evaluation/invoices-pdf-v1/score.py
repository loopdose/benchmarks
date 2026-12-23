"""Turn the latest jobs into the published comparison (comparison.json)."""
import json
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
res = json.loads((HERE / "results.json").read_text())
contract = json.loads((HERE / "contract.json").read_text())
manifest = json.loads((HERE / "manifest.json").read_text())
cands = []
for s in res["candidates"]:
    job = json.loads((HERE / "jobs" / (s["job_id"] + ".json")).read_text())
    tiers = defaultdict(lambda: {"attempted": 0, "accepted": 0})
    fields = defaultdict(int)
    for u in job["units"]:
        tiers[u["tier"]]["attempted"] += 1
        tiers[u["tier"]]["accepted"] += int(u["accepted"])
        for k, ok in u["fields"].items():
            fields[k] += int(ok)
    n = len(job["units"])
    r = job["receipt"]
    cands.append({
        "capability_id": s["id"], "status": "measured", "label": s["label"], "chain": s["chain"],
        "engine": " + ".join(res["tools"][t] for t in ({"pdf_text": "pdftotext", "ocr": "tesseract"}[c] for c in s["chain"])),
        "settings": "pdftotext -layout; OCR: pdftoppm 180 dpi, tesseract -l eng --psm 6; one shared parser",
        "run_at": r["date_utc"], "attempted": r["attempted"], "accepted": r["accepted"], "retries": r["retries"],
        "acceptance_rate": r["acceptance_rate"], "meets_minimum": r["meets_minimum"],
        "by_tier": dict(tiers), "field_match_rate": {k: round(v / n, 3) for k, v in fields.items()},
        "provider_fees": {"amount": 0, "currency": "EUR"},
        "cost_per_accepted_result": {"amount": 0, "currency": "EUR", "basis": "provider fees only"},
        "compute_seconds": s["seconds"], "compute_seconds_per_accepted": round(s["seconds"] / r["accepted"], 3) if r["accepted"] else None,
        "evidence_level": "measured_execution", "receipt": r,
    })
comparison = {
    "id": "invoices-pdf-v1", "title": "Invoice fields from PDF: text layer, OCR, or both",
    "dataset": {"name": manifest["dataset"], "units": len(manifest["items"]), "synthetic": True, "tiers": ["digital", "scan", "hybrid"], "source": "evaluation/invoices-pdf-v1"},
    "contract": contract,
    "method": "20 frozen synthetic PDF invoices. Each candidate runs the same shared parser; the strategy tries the text layer first and falls back to OCR only when fields are missing (it never looks at the reference). Verified with field_match: reference, date and amount must all match. First measured by Codex, then re-run independently by Claude on another machine with the same counts.",
    "limits": "One simple template; real invoices vary more. The text layer cannot read scanned pages, so its score depends on the share of digital PDFs (8 of 20 here). Times are summed wall time on a test machine, not money. Provider fees are €0; compute is not converted to euros, so the full cost per accepted result is not measured.",
    "published_at": res["cycle"], "candidates": cands,
}
(HERE / "comparison.json").write_text(json.dumps(comparison, indent=1) + "\n")
print("comparison.json", [(c["capability_id"], c["accepted"], c["compute_seconds"]) for c in cands])
