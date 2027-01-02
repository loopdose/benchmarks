import duckdb,hashlib
from pathlib import Path
db=duckdb.connect()
db.execute("CREATE TABLE flags AS SELECT * FROM read_json_auto('flags-v4.jsonl',format='newline_delimited',sample_size=-1)")
assert db.execute('select count(*),count(distinct id),count(distinct sha256) from flags').fetchone()==(20000,20000,20000)
db.execute("COPY (SELECT * FROM flags ORDER BY id) TO 'reproduced.parquet' (FORMAT parquet, COMPRESSION zstd)")
for query in db.extract_statements(Path('queries.sql').read_text().replace("paired.parquet","reproduced.parquet")):
    result=db.execute(query)
    values=result.fetchall()
    if values:
        print(' '.join(d[0] for d in result.description))
        for row in values:print(*('all' if v is None else v for v in row))
for a,b in [('flags','invoices'),('invoices','flags')]:
    assert not db.execute(f'SELECT * FROM {a} EXCEPT ALL SELECT * FROM {b}').fetchall()
for field in ['supplier','vat_id','invoice_number','invoice_date','total','pass']:
    a,b='v1_'+field,'v2_'+field
    print(field,*db.execute(f'SELECT countif({a}),countif({b}),countif({a} and not {b}),countif({b} and not {a}) FROM invoices').fetchone())
print('DuckDB',duckdb.__version__,'Parquet SHA256',hashlib.sha256(Path('reproduced.parquet').read_bytes()).hexdigest())
if Path('paired.parquet').exists():
    print('Disagreements with published rows',db.execute("select count(*) from (select * from invoices except all select * from read_parquet('paired.parquet'))").fetchone()[0])
