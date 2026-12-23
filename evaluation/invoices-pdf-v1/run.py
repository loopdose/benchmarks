"""Measure local capabilities on the frozen PDF invoice set and write receipts.

Ideas from the Codex benchmark engine candidate v0.1 (23 Dec 2026): approved
local adapters only, a job key built from contract, dataset, candidate, code,
tool versions and cycle, and reuse of finished jobs, so a repeated cycle runs
nothing twice. Verification and receipts call the canonical JavaScript protocol via a local bridge.
New runs are written only to versioned runs/ directories, never to published evidence.

Usage: python3 run.py --cycle 2026-12-23
"""
import argparse
import hashlib
import json
import re
import subprocess
import platform
import datetime as dt
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
def protocol(op, contract, **kwargs):
    request = json.dumps({"op": op, "contract": contract, **kwargs}, allow_nan=False)
    return json.loads(subprocess.run(["node", str(HERE / "protocol-bridge.mjs")],
        input=request, text=True, capture_output=True, timeout=30, check=True).stdout)


def run(args):
    return subprocess.run(args, capture_output=True, timeout=30, check=True).stdout.decode("utf-8", "replace")


def pdf_text(path):
    return run(["pdftotext", "-layout", str(path), "-"])


def ocr(path):
    with tempfile.TemporaryDirectory() as t:
        run(["pdftoppm", "-r", "180", "-singlefile", "-png", str(path), str(Path(t) / "page")])
        return run(["tesseract", str(Path(t) / "page.png"), "stdout", "-l", "eng", "--psm", "6"])


ADAPTERS = {"pdf_text": pdf_text, "ocr": ocr}
CANDIDATES = [
    {"id": "poppler-pdftotext", "label": "Poppler pdftotext", "chain": ["pdf_text"]},
    {"id": "tesseract-ocr", "label": "Tesseract OCR", "chain": ["ocr"]},
    {"id": "strategy-text-then-ocr", "label": "Text first, OCR fallback (strategy using both)", "chain": ["pdf_text", "ocr"]},
]


def parse_invoice(s):
    """One shared parser for every candidate (from the Codex candidate)."""
    refs = re.findall(r"\bINV\s*[-–]\s*(\d{6})\b", s, re.I)
    dates = re.findall(r"\b(20\d\d-\d\d-\d\d)\b", s)
    amounts = re.findall(r"\bEUR\s+(\d+\.\d{2})\b", s, re.I)
    return {"ref": "INV-" + refs[0] if len(refs) == 1 else None,
            "date": dates[0] if len(dates) == 1 else None,
            "amount": amounts[0] if len(amounts) == 1 else None}


def complete(out):
    # The fallback looks only at whether fields were found, never at the reference.
    return all(out.get(k) for k in ("ref", "date", "amount"))


def tool_versions():
    v = {"pdftotext": (subprocess.run(["pdftotext", "-v"], capture_output=True, text=True).stderr.splitlines() or ["?"])[0],
         "tesseract": run(["tesseract", "--version"]).splitlines()[0]}
    v["pdftoppm"] = (subprocess.run(["pdftoppm", "-v"], capture_output=True, text=True, check=True).stderr.splitlines() or ["?"])[0]
    v["python"] = platform.python_version()
    v["node"] = run(["node", "--version"]).strip()
    v["platform"] = platform.system() + "-" + platform.machine()
    return v


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cycle", required=True)
    a = p.parse_args()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", a.cycle):
        raise SystemExit("Invalid cycle")
    dt.date.fromisoformat(a.cycle)
    manifest = json.loads((HERE / "manifest.json").read_text())
    contract = json.loads((HERE / "contract.json").read_text())
    if not manifest.get("synthetic") or len(manifest["items"]) != 20 or len({it["id"] for it in manifest["items"]}) != 20:
        raise SystemExit("Expected the frozen 20-unit synthetic benchmark")
    for it in manifest["items"]:
        if not re.fullmatch(r"fixtures/D[0-9]{2}\.pdf", it["file"]):
            raise SystemExit("Unexpected fixture path")
        if sha((HERE / it["file"]).read_bytes()) != it["sha256"]:
            raise SystemExit("Fixture changed after freezing: " + it["file"])
    versions = tool_versions()
    fingerprint = protocol("fingerprint", contract)
    dataset = sha(json.dumps(manifest["items"], sort_keys=True).encode())
    code = sha(b"".join((HERE / f).read_bytes() for f in (
        "run.py", "protocol-bridge.mjs", "../../contract.mjs", "../../verify.mjs", "../../receipt.mjs")))
    run_key = sha(json.dumps({"cycle": a.cycle, "tools": versions, "code": code,
                              "contract": fingerprint, "dataset": dataset}, sort_keys=True).encode())
    run_dir = HERE / "runs" / run_key
    out = run_dir / "jobs"
    out.mkdir(parents=True, exist_ok=True)
    summary = []
    for cand in CANDIDATES:
        identity = {"contract": fingerprint, "dataset": dataset,
                    "candidate": cand, "tools": versions, "code": code, "cycle": a.cycle}
        key = sha(json.dumps(identity, sort_keys=True).encode())
        path = out / (key + ".json")
        if path.exists():
            job = json.loads(path.read_text())
            reused = True
        else:
            items, units, retries, total_ms = [], [], 0, 0
            for it in manifest["items"]:
                out_fields, route, ms = {}, [], 0
                for step in cand["chain"]:
                    t0 = time.perf_counter()
                    try:
                        out_fields = parse_invoice(ADAPTERS[step](HERE / it["file"]))
                    except (subprocess.SubprocessError, OSError):
                        out_fields = {}
                    ms += round((time.perf_counter() - t0) * 1000)
                    route.append(step)
                    if complete(out_fields):
                        break
                retries += len(route) - 1
                total_ms += ms
                items.append({"id": it["id"], "output": out_fields, "reference": it["reference"]})
                units.append({"id": it["id"], "tier": it["tier"], "route": route, "ms": ms})
            engine = " + ".join(versions[{"pdf_text": "pdftotext", "ocr": "tesseract"}[step]] for step in cand["chain"])
            report = protocol("measure", contract, items=items, capability={"id": cand["id"], "version": engine}, retries=retries, latency_ms=total_ms)
            v = report["verification"]
            for u, r in zip(units, v["items"]):
                u["accepted"] = r["accepted"]
                u["fields"] = r["fields"]
            receipt = report["receipt"]
            job = {"job_id": key, "identity": identity, "receipt": receipt, "units": units}
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(job, indent=1) + "\n")
            tmp.replace(path)
            reused = False
        r = job["receipt"]
        if (job["identity"] != identity or job["job_id"] != key or r["contract_fingerprint"] != fingerprint
                or r["capability"]["id"] != cand["id"] or r["attempted"] != len(manifest["items"])
                or [u["id"] for u in job["units"]] != [it["id"] for it in manifest["items"]]
                or r["accepted"] != sum(u["accepted"] for u in job["units"])
                or r["evidence_mode"] != "synthetic_benchmark" or r["independent_status"] != "not_established"
                or r["payment_status"] != "not_evaluated" or r["full_cost_micros"] is not None):
            raise ValueError("Invalid cached evidence")
        summary.append({"id": cand["id"], "label": cand["label"], "chain": cand["chain"], "accepted": r["accepted"], "attempted": r["attempted"],
                        "retries": r["retries"], "seconds": round(r["latency_ms"] / 1000, 2), "meets_minimum": r["meets_minimum"], "job_id": key, "reused": reused})
        print(f"{cand['id']}: {r['accepted']}/{r['attempted']} in {r['latency_ms'] / 1000:.2f} s{' (reused)' if reused else ''}")
    (run_dir / "results.json").write_text(json.dumps({"cycle": a.cycle, "tools": versions, "contract_fingerprint": fingerprint, "candidates": summary}, indent=1) + "\n")

    print("Review-only results:", run_dir)


if __name__ == "__main__":
    main()
