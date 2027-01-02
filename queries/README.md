# Which errors would a total-only test hide?

Run `python queries/run.py` from the repository root with DuckDB 2.0.1. Alternatively run [decision.sql](decision.sql) in one DuckDB session from that root.

| Output | Expected result |
| --- | --- |
| Correct total, another field wrong | 13,130 / 14,920 correct totals |
| Switch v1 to v2 | 645 gains, 225 losses, 420 net gains, 523 net gains in French |
| Hypothetical 90% minimum | Neither qualifies. Break-even batch cost ratio ≈ 1.3066 if both were eligible. |

## Query a remote copy

With DuckDB's HTTP support enabled, replace the local view definition with this pinned source. Run the same SELECT statements afterwards.

```sql
CREATE OR REPLACE TEMP VIEW paired AS
SELECT * FROM read_parquet('https://huggingface.co/datasets/Loopdose/document-tool-benchmarks/resolve/47f82d17e82001a2e2086b19bdec06b08aef6ee3/paired.parquet');
```

For capture, layout, payment and language breakdowns, run the [original five queries](../evaluation/invoices-multilingual-20k/queries.sql) in their own directory. [Expected output](../evaluation/invoices-multilingual-20k/results.txt) · [Methods](../METHODOLOGY.md)
