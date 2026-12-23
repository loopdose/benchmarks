"""Compare the newest review-only run of each task with its published results.
Prints a Markdown report and exits 1 if any accepted count changed (used by the weekly workflow)."""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASKS = ["invoices-pdf-v1", "tables-pdf-v1", "docs-to-text-v1"]
lines, changed = [], False
for task in TASKS:
    pub = json.loads((HERE / task / "results.json").read_text())
    runs = sorted((HERE / task / "runs").glob("*/results.json"), key=lambda p: p.stat().st_mtime)
    if not runs:
        lines.append(f"- **{task}**: no new run found"); changed = True; continue
    new = json.loads(runs[-1].read_text())
    key = lambda c: c.get("label") or c["id"]
    old = {key(c): c["accepted"] for c in pub["candidates"]}
    for c in new["candidates"]:
        before = old.get(key(c))
        if before != c["accepted"]:
            changed = True
            lines.append(f"- **{task}** · {key(c)}: published {before}, now {c['accepted']}/{c['attempted']}")
    tools_changed = {k: (pub["tools"].get(k), v) for k, v in new["tools"].items() if pub["tools"].get(k) not in (None, v) and k not in ("python", "platform", "node")}
    if tools_changed:
        lines.append(f"- **{task}** tool versions differ: " + ", ".join(f"{k} {a} → {b}" for k, (a, b) in tools_changed.items()))
print("# Weekly benchmark: " + ("results changed" if changed else "no change") + "\n")
print("\n".join(lines) if lines else "All accepted counts match the published results.")
sys.exit(1 if changed else 0)
