"""Turn a published run (results.json + jobs/) into comparison.json for the web and API.
Usage: python3 score_generic.py <folder>   (folder holds meta.json with title, method, limits)"""
import json, sys
from collections import defaultdict
from pathlib import Path

d = Path(sys.argv[1]).resolve()
res = json.loads((d / "results.json").read_text()); contract = json.loads((d / "contract.json").read_text())
manifest = json.loads((d / "manifest.json").read_text()); meta = json.loads((d / "meta.json").read_text())
cands = []
for s in res["candidates"]:
    job = json.loads((d / "jobs" / (s["job_id"] + ".json")).read_text()); r = job["receipt"]
    tiers = defaultdict(lambda: {"attempted": 0, "accepted": 0}); fields = defaultdict(int); n = len(job["units"])
    for u in job["units"]:
        tiers[u["tier"]]["attempted"] += 1; tiers[u["tier"]]["accepted"] += int(u["accepted"])
        if "fields" in u:
            for k, ok in u["fields"].items(): fields[k] += int(ok)
        else:
            fields["cells"] += u["fields_matched"]
    width = len(contract["acceptance"]["fields"]) if "cells" in fields else 1
    cands.append({
        "capability_id": s["id"], "status": "measured", "label": s["label"], "engine": r["capability"]["version"],
        "settings": s["settings"], "run_at": r["date_utc"], "attempted": r["attempted"], "accepted": r["accepted"],
        "retries": r["retries"], "acceptance_rate": r["acceptance_rate"], "meets_minimum": r["meets_minimum"],
        "by_tier": dict(tiers), "field_match_rate": {k: round(v / n / width, 3) for k, v in fields.items()},
        "provider_fees": {"amount": 0, "currency": "EUR"},
        "cost_per_accepted_result": {"amount": 0, "currency": "EUR", "basis": "provider fees only"} if r["accepted"] else None,
        "compute_seconds": s["seconds"], "compute_seconds_per_accepted": round(s["seconds"] / r["accepted"], 3) if r["accepted"] else None,
        "evidence_level": "measured_execution", "receipt": r})
comparison = {"id": manifest["dataset"].replace("loopdose-", ""), "title": meta["title"],
    "dataset": {"name": manifest["dataset"], "units": len(manifest["items"]), "synthetic": True,
                "tiers": sorted({it["tier"] for it in manifest["items"]}), "source": "evaluation/" + d.name},
    "contract": contract, "method": meta["method"], "limits": meta["limits"], "published_at": res["cycle"], "candidates": cands}
(d / "comparison.json").write_text(json.dumps(comparison, indent=1) + "\n")
print(comparison["id"], [(c["label"], c["accepted"], c["compute_seconds"]) for c in cands])
