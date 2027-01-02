"""Measure free document-to-text converters on the frozen synthetic Office files.

Same protocol as invoices-pdf-v1 and tables-pdf-v1: hash-checked fixtures, one
shared parser for every candidate (it never sees the reference), verification
and receipts through the canonical JavaScript protocol (protocol-bridge.mjs).

Usage: python3 run.py --cycle 2026-12-23 [--publish]
"""
import argparse, hashlib, json, platform, re, subprocess, tempfile, time
from pathlib import Path
from importlib.metadata import version as pkg_version

HERE = Path(__file__).resolve().parent


def protocol(op, contract, **kw):
    req = json.dumps({"op": op, "contract": contract, **kw}, allow_nan=False)
    return json.loads(subprocess.run(["node", str(HERE / "protocol-bridge.mjs")], input=req, text=True,
                                     capture_output=True, timeout=30, check=True).stdout)


def sh(args, timeout=120):
    return subprocess.run(args, capture_output=True, timeout=timeout, check=True).stdout.decode("utf-8", "replace")


def markitdown(path):
    from markitdown import MarkItDown
    return MarkItDown().convert(str(path)).text_content


def pandoc(path):
    return sh(["pandoc", "-f", path.suffix.lower()[1:], str(path), "-t", "plain", "--wrap=none"])


def libreoffice(path):
    """Text for Word, every sheet as CSV for Excel, PDF then pdftotext for PowerPoint."""
    with tempfile.TemporaryDirectory() as t:
        ext = path.suffix.lower()
        target = {".docx": "txt:Text (encoded):UTF8",
                  ".xlsx": "csv:Text - txt - csv (StarCalc):44,34,76,1,,0,false,true,false,false,false,-1",
                  ".pptx": "pdf"}[ext]
        sh(["soffice", "--headless", "-env:UserInstallation=file://" + t + "/profile", "--convert-to", target, "--outdir", t, str(path)])
        files = sorted(p for p in Path(t).iterdir() if p.is_file())
        if ext == ".pptx":
            return sh(["pdftotext", "-layout", str(files[0]), "-"])
        return "\n".join(p.read_text("utf-8", "replace") for p in files)


CANDIDATES = [
    {"id": "markitdown", "label": "MarkItDown", "fn": markitdown, "settings": "MarkItDown().convert() defaults"},
    {"id": "pandoc-conversion", "label": "Pandoc", "fn": pandoc, "settings": "pandoc -t plain (reads DOCX; no XLSX/PPTX reader in 3.1)"},
    {"id": "libreoffice", "label": "LibreOffice headless", "fn": libreoffice, "settings": "DOCX to txt; XLSX to CSV, all sheets; PPTX to PDF, then pdftotext"},
]


def parse(text):
    """Shared parser: each labelled fact must appear exactly once (labels may sit in a neighbouring cell or table column)."""
    def one(pattern):
        found = set(re.findall(pattern, text or ""))
        return found.pop() if len(found) == 1 else None
    return {"ref": one(r"\bDOC-\d{6}\b"),
            "date": one(r"Issued\W{0,40}(20\d\d-\d\d-\d\d)"),
            "total": one(r"Total\W{0,40}EUR\s*([\d,]+\.\d\d)"),
            "owner": one(r"Owner\W{0,40}([A-Z][a-z]+ [A-Z][a-z]+)")}


def versions():
    v = {"markitdown": pkg_version("markitdown"), "pandoc": sh(["pandoc", "--version"]).splitlines()[0],
         "libreoffice": sh(["soffice", "--version"]).split("(")[0].strip(),
         "python": platform.python_version(), "platform": platform.system() + "-" + platform.machine()}
    return v


ENGINE = {"markitdown": "markitdown", "pandoc-conversion": "pandoc", "libreoffice": "libreoffice"}
sha = lambda b: hashlib.sha256(b).hexdigest()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cycle", required=True); ap.add_argument("--publish", action="store_true")
    a = ap.parse_args()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", a.cycle): raise SystemExit("Invalid cycle")
    manifest = json.loads((HERE / "manifest.json").read_text()); contract = json.loads((HERE / "contract.json").read_text())
    for it in manifest["items"]:
        if not re.fullmatch(r"fixtures/O[0-9]{2}\.(docx|xlsx|pptx)", it["file"]) or sha((HERE / it["file"]).read_bytes()) != it["sha256"]:
            raise SystemExit("Fixture changed after freezing: " + it["file"])
    v = versions(); fp = protocol("fingerprint", contract)
    if v["libreoffice"].startswith("LibreOfficeDev 26.8.0.0.alpha0 2c87e51"):
        raise SystemExit("Unsafe temporary file growth observed on this development build. Use stable LibreOffice (reference 24.2.7.2).")
    dataset = sha(json.dumps(manifest["items"], sort_keys=True).encode())
    code = sha((HERE / "run.py").read_bytes() + (HERE / "protocol-bridge.mjs").read_bytes())
    key = sha(json.dumps({"cycle": a.cycle, "tools": v, "code": code, "contract": fp, "dataset": dataset}, sort_keys=True).encode())
    out_dir = HERE if a.publish else HERE / "runs" / key
    (out_dir / "jobs").mkdir(parents=True, exist_ok=True)
    summary = []
    for cand in CANDIDATES:
        items, units, total_ms = [], [], 0
        for it in manifest["items"]:
            t0 = time.perf_counter()
            try:
                out = parse(cand["fn"](HERE / it["file"]))
            except Exception:
                out = parse("")
            ms = round((time.perf_counter() - t0) * 1000); total_ms += ms
            items.append({"id": it["id"], "output": out, "reference": it["reference"]})
            units.append({"id": it["id"], "tier": it["tier"], "ms": ms})
        rep = protocol("measure", contract, items=items, capability={"id": cand["id"], "version": v[ENGINE[cand["id"]]]}, retries=0, latency_ms=total_ms)
        for u, r in zip(units, rep["verification"]["items"]):
            u["accepted"] = r["accepted"]; u["fields"] = r["fields"]
        r = rep["receipt"]; meta = {k: cand[k] for k in ("id", "label", "settings")}
        job_id = sha(json.dumps([key, meta], sort_keys=True).encode())
        (out_dir / "jobs" / (job_id + ".json")).write_text(json.dumps({"job_id": job_id, "candidate": meta, "receipt": r, "units": units}, indent=1) + "\n")
        summary.append({**meta, "accepted": r["accepted"], "attempted": r["attempted"], "seconds": round(total_ms / 1000, 2), "meets_minimum": r["meets_minimum"], "job_id": job_id})
        print(f"{cand['label']}: {r['accepted']}/{r['attempted']} in {total_ms / 1000:.2f} s")
    (out_dir / "results.json").write_text(json.dumps({"cycle": a.cycle, "tools": v, "contract_fingerprint": fp, "candidates": summary}, indent=1) + "\n")
    print("written:", out_dir)


if __name__ == "__main__":
    main()
