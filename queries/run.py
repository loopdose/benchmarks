"""Run the local SQL example and emit JSON on stdout."""
import json
import os
from pathlib import Path
import duckdb

os.chdir(Path(__file__).resolve().parents[1])
db = duckdb.connect()
output = []
for query in db.extract_statements(Path('queries/decision.sql').read_text()):
    result = db.execute(query)
    rows = result.fetchall()
    if rows:
        output.append([dict(zip([c[0] for c in result.description], row)) for row in rows])
print(json.dumps(output, indent=2))
