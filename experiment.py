"""Experiment readout. Run after build.py: python experiment.py"""
import sqlite3
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
here=Path(__file__).parent; out=here/'outputs'; con=sqlite3.connect(here/'data'/'zippto.db')
o=pd.read_sql('select * from orders',con); e=pd.read_sql('select * from experiment',con); c=pd.read_sql('select * from customers',con)
users=e.merge(c,on='customer_id',how='left').set_index('customer_id')
T=(users.experiment_group=='free_delivery').to_numpy()
o['night']=(o.period=='night').astype(int); o['day']=1-o.night
o['cm']=o.net_revenue-o.rider_cost-o.packaging_cost; o['cm_ref']=o.cm-o.refund
def per_user(d):
    d=d.assign(night_cm=d.cm*d.night,night_gmv=d.gmv*d.night)
    a=d.groupby('customer_id').agg(orders=('gmv','size'),night_orders=('night','sum'),day_orders=('day','sum'),gmv=('gmv','sum'),
        night_gmv=('night_gmv','sum'),cm=('cm','sum'),night_cm=('night_cm','sum'),cm_after_refunds=('cm_ref','sum'))
    return a.reindex(users.index,fill_value=0)
post=per_user(o[o.since_launch==1]); pre=per_user(o[o.since_launch==0])
for d in (post,pre):
    d['ordered']=(d.orders>0).astype(float); d['night_converted']=(d.night_orders>0).astype(float)
def welch(x):
    a,b=x[T].astype(float),x[~T].astype(float); diff=a.mean()-b.mean()
    se=np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b)); p=stats.ttest_ind(a,b,equal_var=False).pvalue
    return dict(control=b.mean(),free=a.mean(),diff=diff,lo=diff-1.96*se,hi=diff+1.96*se,lift_pct=100*diff/b.mean() if b.mean() else np.nan,p=p)
# 1. Randomisation checks
n1,n0=T.sum(),(~T).sum()
srm=stats.chisquare([n1,n0]).pvalue
bal=[dict(metric=f'pre-launch {m} per user',**welch(pre[m])) for m in ['orders','gmv','cm','ordered']]
for city in ['Bengaluru','Mumbai','Gurugram','Hyderabad']:
    bal.append(dict(metric=f'share in {city}',**welch((users.city==city).astype(float))))
tenure=(pd.Timestamp('2026-09-28')-pd.to_datetime(users.signup_date)).dt.days
bal.append(dict(metric='tenure days',**welch(tenure)))
pd.DataFrame(bal).to_csv(out/'exp_balance.csv',index=False)
# 2. Effects per assigned user
rows=[dict(metric=m,**welch(post[m])) for m in ['night_converted','ordered','night_orders','day_orders','orders','gmv','cm','cm_after_refunds','night_cm']]
# CUPED for the main outcomes (pre-period value as covariate)
for m in ['night_orders','orders','cm']:
    x=pre['orders' if m=='night_orders' else m].astype(float); y=post[m].astype(float)
    theta=np.cov(x,y)[0,1]/x.var(ddof=1); rows.append(dict(metric=m+' (CUPED)',**welch(y-theta*(x-x.mean()))))
# Ratio metrics: bootstrap users
rng=np.random.default_rng(42)
def ratio(num,den,B=2000):
    res={}
    A=[(post[num].to_numpy(float)[m],post[den].to_numpy(float)[m]) for m in (T,~T)]
    boot=[]
    for x,y in A:
        boot.append(np.array([x[i].sum()/y[i].sum() for i in (rng.integers(0,len(x),len(x)) for _ in range(B))]))
    f,c_=[x.sum()/y.sum() for x,y in A]; d=boot[0]-boot[1]
    p=min(1,2*min((d<=0).mean(),(d>=0).mean()))
    return dict(control=c_,free=f,diff=f-c_,lo=np.quantile(d,.025),hi=np.quantile(d,.975),lift_pct=100*(f/c_-1),p=max(p,1/B))
for name,a,b in [('AOV all orders','gmv','orders'),('AOV night orders','night_gmv','night_orders'),('margin per order, all','cm','orders'),('margin per order, night','night_cm','night_orders')]:
    rows.append(dict(metric=name,**ratio(a,b)))
pd.DataFrame(rows).to_csv(out/'exp_effects.csv',index=False)
# 3. Novelty: weekly lift in night orders per assigned user
wk=[]
for w in sorted(o[o.since_launch==1].week.unique()):
    x=per_user(o[o.week==w]); r=welch(x.night_orders); wk.append(dict(launch_week=int(w-8),**r,lift_lo=100*r['lo']/r['control'],lift_hi=100*r['hi']/r['control']))
wk=pd.DataFrame(wk); wk.to_csv(out/'exp_weekly.csv',index=False)
# trend in user-level effect: each user's slope across weeks, compared between arms
W=np.column_stack([per_user(o[o.week==w]).night_orders.to_numpy(float) for w in range(9,17)])
k=np.arange(8)-3.5; slope=W@k/(k@k); trend=welch(pd.Series(slope,index=users.index))
# 4. By city
city=[]
for name in ['Bengaluru','Mumbai','Gurugram','Hyderabad']:
    m=(users.city==name).to_numpy(); 
    for metric in ['night_orders','cm']:
        a,b=post[metric][T&m],post[metric][~T&m]; d=a.mean()-b.mean(); se=np.sqrt(a.var()/len(a)+b.var()/len(b))
        city.append(dict(city=name,metric=metric,control=b.mean(),free=a.mean(),diff=d,lo=d-1.96*se,hi=d+1.96*se))
pd.DataFrame(city).to_csv(out/'exp_city.csv',index=False)
# 5. Scenarios: 8-week night profit if ALL users were charged Rs25 (control) or nothing (free)
sn=pd.read_sql('select city,sum(store_cost) cost,count(*) store_nights from store_nights group by city',con).set_index('city')
nightpost=o[(o.since_launch==1)&(o.night==1)]
sc=[]
for grp,size in [('control',n0),('free_delivery',n1)]:
    for name,g in nightpost[nightpost.experiment_group==grp].groupby('city'):
        k_=len(users)/size; n=len(g)*k_; cm=g.cm.sum()*k_
        sc.append(dict(scenario=grp,city=name,night_orders=n,cm_before_store=cm,store_cost=sn.cost[name],profit=cm-sn.cost[name],
                  profit_after_refunds=cm-g.refund.sum()*k_-sn.cost[name],
                  orders_per_store_night=n/sn.store_nights[name],breakeven_orders_per_store_night=2300/(cm/n)))
pd.DataFrame(sc).to_csv(out/'scenarios.csv',index=False)
# 6. Weekly trend and users
t=o.groupby(['week','period']).size().unstack(fill_value=0); t.to_csv(out/'weekly_orders.csv')
print('arms',n1,n0,'SRM p',round(srm,3),'trend',{k:round(float(v),5) for k,v in trend.items()})
for f in ['exp_balance','exp_effects','exp_weekly','exp_city','scenarios','weekly_orders']:
    print('\n==',f); print(pd.read_csv(out/f'{f}.csv').round(3).to_string(index=False))
