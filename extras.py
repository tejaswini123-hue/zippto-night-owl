"""Run-rate, habit, day-order and forecast analyses. Run after build.py."""
import sqlite3
from pathlib import Path
import numpy as np, pandas as pd
here=Path(__file__).parent; out=here/'outputs'; con=sqlite3.connect(here/'data'/'zippto.db')
o=pd.read_sql('select * from orders',con); e=pd.read_sql('select * from experiment',con)
o['cm']=o.net_revenue-o.rider_cost-o.packaging_cost
size=e.experiment_group.value_counts(); N=len(e)
night=o[(o.since_launch==1)&(o.period=='night')]
# Run-rate, last 4 weeks, if every user behaved like control (Rs25 fee). 112 store-nights per city.
r=night[(night.week>=13)&(night.experiment_group=='control')].groupby('city').agg(n=('cm','size'),cm=('cm','sum'),refund=('refund','sum'))*N/size['control']
r['orders_per_store_night']=r.n/112; r['cm_per_order']=r.cm/r.n; r['breakeven']=2300/r.cm_per_order
r['profit_4wk']=r.cm-112*2300; r['profit_4wk_after_refunds']=r.profit_4wk-r.refund
r['profit_4wk_2_stores']=r.cm-56*2300
r.to_csv(out/'runrate.csv')
# Habit: of users with a night order in launch week 1, share ordering at night in each later week
h=[]
for g in ['control','free_delivery']:
    n=night[night.experiment_group==g]; first=set(n[n.week==9].customer_id)
    for w in range(10,17): h.append(dict(group=g,launch_week=w-8,retained_pct=100*len(first&set(n[n.week==w].customer_id))/len(first)))
pd.DataFrame(h).to_csv(out/'retention.csv',index=False)
# Day orders: night adopters vs others, 8 weeks before and after (descriptive, self-selected)
ad=set(night.customer_id); d=o[o.period=='day'].copy(); d['adopter']=d.customer_id.isin(ad)
t=d.groupby(["adopter","since_launch"]).size().unstack().astype(float)
for a in t.index: t.loc[a]=t.loc[a]/(len(ad) if a else N-len(ad))
t.columns=['day_orders_per_user_pre','day_orders_per_user_post']; t.to_csv(out/'adopters.csv')
# 4-week night forecast by city: recent 4-week level x day-of-week factor; backtest on last 2 weeks
day=night.groupby(['order_date','city']).size().unstack(); day.index=pd.to_datetime(day.index)
def fc(train,dates):
    last=train.iloc[-28:]; level=last.mean(); dow=train.groupby(train.index.dayofweek).mean()/train.mean()
    return pd.DataFrame([level*dow.loc[d.dayofweek] for d in dates],index=dates)
test=day.iloc[-14:]; p=fc(day.iloc[:-14],test.index)
mape=(np.abs(p-test)/test).mean()*100
f=fc(day,pd.date_range(day.index[-1]+pd.Timedelta(days=1),periods=28))
f.round(0).to_csv(out/'forecast_daily.csv',index_label='date')
w=f.groupby(np.arange(28)//7+1).sum().round(0); w.index.name='forecast_week'; w.to_csv(out/'forecast_weekly.csv')
mape.to_csv(out/'forecast_backtest_mape.csv',header=['mape_pct'])
for x in ['runrate','retention','adopters','forecast_weekly','forecast_backtest_mape']:
    print('\n==',x); print(pd.read_csv(out/f'{x}.csv').round(2).to_string(index=False))
