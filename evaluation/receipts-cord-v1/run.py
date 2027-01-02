"""Measure local OCR on CORD v2 (real Indonesian receipt photos, CC BY 4.0).

The images are not stored here. Download the test split once from Hugging Face
(naver-clova-ix/cord-v2, data/test-00000-of-00001-9c204eb3f4e11791.parquet,
234,202,795 bytes) and pass its path. The file is checked against its SHA-256.

Rule: the receipt total, exact. The "Rp" currency prefix in 6 references is removed. Units: the 95 of 100 test receipts whose ground
truth has a total (gt_parse.total.total_price). One shared parser for every
candidate, written before any run and not tuned on these results.

Usage: python3 -I run.py --cycle 2026-12-24 --parquet /path/to/test-....parquet
"""
import argparse
import datetime as dt
import hashlib
import json
import platform
import re
import subprocess
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARQUET_SHA256 = "51c65f1788faff392abe2a0b55b023eb23e9be551c509138eaa3a832514224e7"
CANDIDATES = [
    {"id": "tesseract-ocr", "label": "Tesseract OCR (page as one block, psm 6)", "psm": "6"},
    {"id": "tesseract-ocr-psm4", "label": "Tesseract OCR (single column, psm 4)", "psm": "4"},
]
EXCLUDE = re.compile(r"SUB\s*-?\s*TOTAL|TOTAL\s*(ITEM|QTY|DISC|PCS|ITEMS)|ITEM\s*TOTAL", re.I)
NUMBER = re.compile(r"\d[\d.,]*\d|\d")


def parse_receipt(text):
    """First line that says TOTAL (not subtotal or item counts): its last number."""
    for line in text.splitlines():
        if re.search(r"TOTAL", line, re.I) and not EXCLUDE.search(line):
            nums = NUMBER.findall(line)
            if nums:
                return {"total": nums[-1]}
    return {"total": None}


def protocol(op, contract, **kwargs):
    request = json.dumps({"op": op, "contract": contract, **kwargs}, allow_nan=False)
    return json.loads(subprocess.run(["node", str(HERE / "protocol-bridge.mjs")], input=request, text=True,
                                     capture_output=True, timeout=60, check=True).stdout)


def ocr(png_bytes, psm):
    with tempfile.TemporaryDirectory() as t:
        p = Path(t) / "r.png"
        p.write_bytes(png_bytes)
        return subprocess.run(["tesseract", str(p), "stdout", "-l", "eng", "--psm", psm],
                              capture_output=True, timeout=60, check=True).stdout.decode("utf-8", "replace")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def load(parquet):
    import pyarrow.parquet as pq
    h = hashlib.sha256()
    with open(parquet, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    if h.hexdigest() != PARQUET_SHA256:
        raise SystemExit("Not the CORD v2 test split this benchmark was frozen on")
    t = pq.read_table(parquet)
    units = []
    for i in range(t.num_rows):
        g = json.loads(t.column("ground_truth")[i].as_py())
        total = (g["gt_parse"].get("total") or {}).get("total_price")
        if isinstance(total, str) and total.strip():
            # 6 references carry the currency ("Rp. 91,000"); the amount is what is compared.
            total = re.sub(r"^\s*Rp\.?\s*", "", total, flags=re.I)
            img = t.column("image")[i].as_py()["bytes"]
            units.append({"id": "cord-test-%03d" % g["meta"]["image_id"], "image": img, "sha256": sha(img),
                          "reference": {"total": total}})
    return units


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--cycle", required=True)
    a.add_argument("--parquet", required=True)
    a = a.parse_args()
    dt.date.fromisoformat(a.cycle)
    contract = json.loads((HERE / "contract.json").read_text())
    units = load(a.parquet)
    manifest = {"dataset": "CORD v2 test split", "source": "https://huggingface.co/datasets/naver-clova-ix/cord-v2",
                "license": "CC BY 4.0", "synthetic": False, "parquet_sha256": PARQUET_SHA256,
                "units": len(units), "excluded": "receipts without gt_parse.total.total_price",
                "items": [{"id": u["id"], "sha256": u["sha256"], "reference": u["reference"]} for u in units]}
    if manifest != json.loads((HERE / "manifest.json").read_text()):
        raise SystemExit("Receipt manifest differs from published evidence")
    runs = HERE / "runs"
    runs.mkdir(exist_ok=True)
    run_dir = Path(tempfile.mkdtemp(prefix=dt.date.fromisoformat(a.cycle).isoformat() + "-", dir=runs))
    (run_dir / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    versions = {"tesseract": subprocess.run(["tesseract", "--version"], capture_output=True, text=True).stdout.splitlines()[0],
                "python": platform.python_version(), "platform": platform.system() + "-" + platform.machine()}
    fingerprint = protocol("fingerprint", contract)
    results = []
    for cand in CANDIDATES:
        items, ms = [], 0
        for u in units:
            t0 = time.perf_counter()
            try:
                out = parse_receipt(ocr(u["image"], cand["psm"]))
            except (subprocess.SubprocessError, OSError):
                out = {"total": None}
            ms += round((time.perf_counter() - t0) * 1000)
            items.append({"id": u["id"], "output": out, "reference": u["reference"]})
        rep = protocol("measure", contract, items=items, capability={"id": cand["id"], "version": versions["tesseract"]},
                       retries=0, latency_ms=ms)
        v = rep["verification"]
        results.append({"id": cand["id"], "label": cand["label"], "accepted": v["accepted"], "attempted": v["attempted"],
                        "acceptance_rate": v["acceptance_rate"], "seconds": round(ms / 1000, 1),
                        "outputs": [{"id": it["id"], "total": it["output"]["total"], "accepted": r["accepted"]}
                                    for it, r in zip(items, v["items"])],
                        "receipt": rep["receipt"]})
        print("%s: %d/%d in %.1f s" % (cand["id"], v["accepted"], v["attempted"], ms / 1000))
    (run_dir / "results.json").write_text(json.dumps({"cycle": a.cycle, "tools": versions, "contract_fingerprint": fingerprint,
                                                   "dataset": manifest["dataset"], "synthetic": False,
                                                   "candidates": results}, indent=1) + "\n")
    print("Review-only results:", run_dir / "results.json")


if __name__ == "__main__":
    main()
