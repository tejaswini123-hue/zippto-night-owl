"""Usage: python build.py <folder with the raw CSVs>"""
import sys, sqlite3, re
from pathlib import Path
import pandas as pd
raw = Path(sys.argv[1]); here = Path(__file__).parent; sqldir = here/'sql' if (here/'sql').exists() else here; out = here/'outputs'; out.mkdir(exist_ok=True); (here/'data').mkdir(exist_ok=True)
con = sqlite3.connect(here/'data'/'zippto.db')
for t in ['orders','std','dedup','clean','refunds','store_nights','raw_orders','stores','experiment','rider_cost','customers']:
    con.execute(f'DROP TABLE IF EXISTS {t}')
for name, f in [('raw_orders','orders'),('stores','stores'),('experiment','experiment_assignment'),('rider_cost','cost_rider_by_hour'),('customers','customers')]:
    pd.read_csv(raw/f'{f}.csv', dtype=str, keep_default_na=False).to_sql(name, con, index=False)
con.executescript((sqldir/'01_clean.sql').read_text()); con.commit()
with open(out/'answers.txt','w') as fh:
    parts = re.split(r'(?m)^-- (Q\d+)\n', (sqldir/'02_questions.sql').read_text())[1:]
    for q, sql in zip(parts[::2], parts[1::2]):
        fh.write(f'{q}\n{pd.read_sql(sql, con).to_string(index=False)}\n\n')
pd.read_sql((sqldir/'03_unit_economics.sql').read_text(), con).to_csv(out/'unit_economics_city_band.csv', index=False)
pd.read_sql('select * from store_nights', con).to_csv(here/'data'/'store_nights.csv', index=False)
pd.read_sql('select customer_id,store_id,city,order_date,hour,week,period,since_launch,experiment_group,gmv,discount,delivery_fee,net_revenue,rider_cost,packaging_cost,refund,on_time from orders', con).to_csv(here/'data'/'orders_clean.csv.gz', index=False)
q = lambda s: con.execute(s).fetchone()[0]
log = [('Raw rows', q('select count(*) from raw_orders')),
 ('legacy_pos rows converted UTC to IST', q("select count(*) from raw_orders where source_system='legacy_pos'")),
 ('Rows with non-canonical city spelling', q("select count(*) from raw_orders where city not in ('Mumbai','Bengaluru','Gurugram','Hyderabad')")),
 ('Duplicate rows removed', q('select (select count(*) from std)-(select count(*) from dedup)')),
 ('Rows after de-duplication', q('select count(*) from dedup')),
 ('Test rows removed', q("select count(*) from dedup where is_test='True'")),
 ('Rows after removing tests', q('select count(*) from clean')),
 ('Refund rows folded into their order', q("select count(*) from clean where status='REFUNDED'")),
 ('Cancelled rows excluded', q("select count(*) from clean where status='CANCELLED'")),
 ('Final delivered orders', q('select count(*) from orders'))]
pd.DataFrame(log, columns=['step','rows']).to_csv(out/'data_quality.csv', index=False)
