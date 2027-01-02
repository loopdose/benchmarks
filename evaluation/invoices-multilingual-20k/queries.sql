-- DuckDB. Each row represents one document and two parsers reading identical OCR.
CREATE OR REPLACE TEMP VIEW invoices AS SELECT * FROM read_parquet('paired.parquet');

-- How many invoices slip through a total-only acceptance rule?
SELECT capture, count(*) AS invoices,
       countif(v2_total) AS total_correct,
       countif(v2_pass) AS five_correct,
       countif(v2_total AND NOT v2_pass) AS other_fields_wrong
FROM invoices GROUP BY GROUPING SETS ((capture),()) ORDER BY capture;

-- What do we gain AND lose by switching parsers? The union is an oracle upper bound.
SELECT series, count(*) AS invoices, countif(v1_pass) AS v1_ok, countif(v2_pass) AS v2_ok,
       countif(v2_pass AND NOT v1_pass) AS gained, countif(v1_pass AND NOT v2_pass) AS lost,
       countif(v1_pass OR v2_pass) AS oracle_upper_bound
FROM invoices GROUP BY GROUPING SETS ((series),()) ORDER BY series;

-- How often is the total correct with and without partial payment? Compare associations only.
SELECT partial, count(*) AS invoices, countif(v1_total) AS v1_amount_ok,
       countif(v2_total) AS v2_amount_ok,
       round(100*avg(v2_total::INT),2) AS v2_amount_pct
FROM invoices WHERE series='classic' GROUP BY partial ORDER BY partial;

-- Compare captures within each language.
SELECT capture, lang, count(*) AS invoices,
       countif(v1_pass) AS v1_ok, countif(v2_pass) AS v2_ok
FROM invoices GROUP BY capture,lang ORDER BY capture,lang;

-- Which field blocks an entire language even when the amount looks good?
SELECT lang, count(*) AS invoices, countif(v2_supplier) AS supplier_ok,
       countif(v2_total) AS total_ok, countif(v1_pass) AS v1_ok, countif(v2_pass) AS v2_ok
FROM invoices GROUP BY lang ORDER BY lang;
