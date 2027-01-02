# The total was right. What else went wrong?

On **20,000 synthetic invoices**, a layout-aware parser matched the amount on **14,920**. Only **1,790** matched all five required fields. A total-only check would miss at least one other field error on **13,130** documents. That is 88.0% of the documents with a correct total.

The comparison isolates two rule-based parsers on the same Tesseract OCR text. It measures this specific pipeline. It cannot rank OCR engines or predict error rates on real invoices.

## Ask the data

Download [paired.parquet](paired.parquet) and run this in DuckDB. Each row represents a distinct invoice, with flags for both parsers.

```sql
SELECT capture, count(*) AS invoices,
       countif(v2_total) AS right_total,
       countif(v2_pass) AS all_five,
       countif(v2_total AND NOT v2_pass) AS missed_by_total_only
FROM read_parquet('paired.parquet')
GROUP BY capture ORDER BY capture;
```

| Simulated capture | Invoices | Correct total | All five | Missed by a total-only check |
| --- | ---: | ---: | ---: | ---: |
| Clean | 5,000 | 4,166 | 655 | 3,511 |
| Scan | 5,000 | 4,142 | 572 | 3,570 |
| Phone photo | 5,000 | 2,708 | 217 | 2,491 |
| Fax | 5,000 | 3,904 | 346 | 3,558 |

## Would you switch parsers?

The simple parser passed 1,370 invoices. The layout-aware parser passed 1,790. Switching gained 645 passes and lost 225. Even an oracle that could pick the right complete output every time would pass only 2,015. That upper bound excludes combining individual fields.

French accounts for a gain of 523 passes, larger than the overall gain of 420. The effect reverses outside French in aggregate. The two parsers share an important failure on Portuguese invoices. Both miss the supplier on all 3,332, even though the second parser gets 2,617 totals right. Their shared rule expects a word boundary after a corporate suffix ending in punctuation. Run `python suffix_check.py` to see the failure on perfectly typed supplier lines. These are frozen baselines. This limitation belongs to the parser, not the Portuguese language.

Try the [five SQL queries](queries.sql), inspect the [recorded outputs](results.txt) or [reproduce the images, OCR and scoring](method.md). The five required fields are legal supplier, supplier VAT ID, invoice number, issue date and total before partial payments. The amount tolerance is 0.01 EUR. The study is separate from the historical 20-PDF sample, with a different contract and input format.

[Decision queries](../../queries/) · [All studies](../../BENCHMARKS.md)
