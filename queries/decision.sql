-- DuckDB, from the repository root. Read only the published file.
CREATE OR REPLACE TEMP VIEW paired AS
SELECT * FROM read_parquet('evaluation/invoices-multilingual-20k/paired.parquet');

-- If the agent needs all five fields, which failures would a total-only test miss?
SELECT count(*) AS invoices, countif(v2_total) AS total_ok, countif(v2_pass) AS all_ok,
       countif(v2_total AND NOT v2_pass) AS missed,
       round(100.0 * countif(v2_total AND NOT v2_pass) / nullif(countif(v2_total),0),2) AS pct_of_correct_totals
FROM paired;

-- Can a switch improve the aggregate while harming specific language groups?
SELECT coalesce(lang,'all') AS language, count(*) AS invoices,
       countif(v2_pass AND NOT v1_pass) AS gained, countif(v1_pass AND NOT v2_pass) AS lost,
       countif(v2_pass) - countif(v1_pass) AS net,
       countif(v1_pass OR v2_pass) AS upper_bound
FROM paired GROUP BY GROUPING SETS ((lang),()) ORDER BY language;

-- Under a hypothetical 90% requirement, is either parser sufficient?
-- With comparable positive batch spend, C2/C1 below the break-even ratio
-- would reduce spend per accepted invoice. No observed price is assumed.
SELECT countif(v1_pass) AS v1_ok, countif(v2_pass) AS v2_ok,
       avg(v1_pass::INT) >= 0.90 AS v1_eligible, avg(v2_pass::INT) >= 0.90 AS v2_eligible,
       round(countif(v2_pass) / nullif(countif(v1_pass),0),4) AS break_even_ratio
FROM paired;
