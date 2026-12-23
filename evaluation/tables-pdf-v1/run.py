"""Measure free table extractors on the frozen synthetic table PDFs.

Same protocol as invoices-pdf-v1: frozen fixtures (hash-checked), one shared
normaliser for every candidate (it never sees the reference), verification and
receipts through the canonical JavaScript protocol (protocol-bridge.mjs).
New runs go to runs/<key>/; --publish writes the reviewed copy used by the web.

Usage: python3 run.py --cycle 2026-12-23 [--publish]
"""
import argparse, hashlib, json, platform, re, subprocess, time, warnings, logging
from pathlib import Path
from importlib.metadata import version as pkg_version

warnings.filterwarnings("ignore"); logging.disable(logging.WARNING)
HERE = Path(__file__).resolve().parent
ROWS, COLS = 6, 5


def protocol(op, contract, **kw):
    req = json.dumps({"op": op, "contract": contract, **kw}, allow_nan=False)
    return json.loads(subprocess.run(["node", str(HERE / "protocol-bridge.mjs")], input=req, text=True,
                                     capture_output=True, timeout=30, check=True).stdout)


def plumber(path, strategy):
    import pdfplumber
    settings = {} if strategy == "lines" else {"vertical_strategy": "text", "horizontal_strategy": "text"}
    with pdfplumber.open(str(path)) as pdf:
        return pdf.pages[0].extract_tables(settings)


def camelot_tables(path, flavor):
    import camelot
    return [t.df.values.tolist() for t in camelot.read_pdf(str(path), pages="1", flavor=flavor)]


def tabula_tables(path):
    import tabula
    dfs = tabula.read_pdf(str(path), pages=1, multiple_tables=True, pandas_options={"header": None, "dtype": str}, silent=True)
    return [[["" if str(v) == "nan" else str(v) for v in row] for row in df.values.tolist()] for df in dfs]


ADAPTERS = {
    "pdfplumber-lines": lambda p: plumber(p, "lines"),
    "pdfplumber-text": lambda p: plumber(p, "text"),
    "camelot-lattice": lambda p: camelot_tables(p, "lattice"),
    "camelot-stream": lambda p: camelot_tables(p, "stream"),
    "tabula-java": tabula_tables,
}
CANDIDATES = [
    {"id": "pdfplumber", "label": "pdfplumber (ruling lines)", "adapter": "pdfplumber-lines", "settings": "extract_tables() defaults"},
    {"id": "pdfplumber", "label": "pdfplumber (text alignment)", "adapter": "pdfplumber-text", "settings": "vertical/horizontal strategy = text"},
    {"id": "camelot", "label": "Camelot lattice", "adapter": "camelot-lattice", "settings": "flavor=lattice"},
    {"id": "camelot", "label": "Camelot stream", "adapter": "camelot-stream", "settings": "flavor=stream"},
    {"id": "tabula", "label": "Tabula", "adapter": "tabula-java", "settings": "tabula-py defaults (guess), header=None, values kept as text"},
]


def normalise(tables):
    """Shared post-processing: biggest table, collapse whitespace, drop empty rows/columns
    and rows with a single non-empty cell (titles or notes caught inside a table)."""
    best = None
    for t in tables or []:
        rows = [[" ".join(str(c or "").split()) for c in r] for r in t]
        rows = [r for r in rows if sum(1 for c in r if c) > 1]
        if not rows:
            continue
        width = max(len(r) for r in rows)
        rows = [r + [""] * (width - len(r)) for r in rows]
        keep = [j for j in range(width) if any(r[j] for r in rows)]
        rows = [[r[j] for j in keep] for r in rows]
        if best is None or sum(map(len, rows)) > sum(map(len, best)):
            best = rows
    out = {}
    for i in range(ROWS):
        for j in range(COLS):
            out[f"r{i}c{j}"] = best[i][j] if best and i < len(best) and j < len(best[i]) and best[i][j] else None
    return out


def versions():
    v = {k: pkg_version(k) for k in ("pdfplumber", "camelot-py", "tabula-py")}
    v["java"] = (subprocess.run(["java", "-version"], capture_output=True, text=True).stderr.splitlines() or ["?"])[-1].strip()
    v["python"] = platform.python_version(); v["platform"] = platform.system() + "-" + platform.machine()
    return v


ENGINE = {"pdfplumber-lines": "pdfplumber", "pdfplumber-text": "pdfplumber", "camelot-lattice": "camelot-py", "camelot-stream": "camelot-py", "tabula-java": "tabula-py"}
sha = lambda b: hashlib.sha256(b).hexdigest()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cycle", required=True); ap.add_argument("--publish", action="store_true")
    a = ap.parse_args()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", a.cycle): raise SystemExit("Invalid cycle")
    manifest = json.loads((HERE / "manifest.json").read_text()); contract = json.loads((HERE / "contract.json").read_text())
    for it in manifest["items"]:
        if not re.fullmatch(r"fixtures/T[0-9]{2}\.pdf", it["file"]) or sha((HERE / it["file"]).read_bytes()) != it["sha256"]:
            raise SystemExit("Fixture changed after freezing: " + it["file"])
    v = versions(); fp = protocol("fingerprint", contract)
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
                out = normalise(ADAPTERS[cand["adapter"]](HERE / it["file"]))
            except Exception:
                out = normalise([])
            ms = round((time.perf_counter() - t0) * 1000); total_ms += ms
            items.append({"id": it["id"], "output": out, "reference": it["reference"]})
            units.append({"id": it["id"], "tier": it["tier"], "ms": ms})
        rep = protocol("measure", contract, items=items, capability={"id": cand["id"], "version": cand["adapter"] + " " + v[ENGINE[cand["adapter"]]]}, retries=0, latency_ms=total_ms)
        for u, r in zip(units, rep["verification"]["items"]):
            u["accepted"] = r["accepted"]; u["fields_matched"] = sum(bool(x) for x in r["fields"].values())
        r = rep["receipt"]; job_id = sha(json.dumps([key, cand], sort_keys=True).encode())
        (out_dir / "jobs" / (job_id + ".json")).write_text(json.dumps({"job_id": job_id, "candidate": cand, "receipt": r, "units": units}, indent=1) + "\n")
        summary.append({**cand, "accepted": r["accepted"], "attempted": r["attempted"], "seconds": round(total_ms / 1000, 2), "meets_minimum": r["meets_minimum"], "job_id": job_id})
        print(f"{cand['label']}: {r['accepted']}/{r['attempted']} in {total_ms / 1000:.2f} s")
    (out_dir / "results.json").write_text(json.dumps({"cycle": a.cycle, "tools": v, "contract_fingerprint": fp, "candidates": summary}, indent=1) + "\n")
    print("written:", out_dir)


if __name__ == "__main__":
    main()
