"""Independent pandas recomputation of the 12 answers from the raw CSVs (no SQL reuse)."""
import sys, pandas as pd
D=sys.argv[1]
o=pd.read_csv(D+'/orders.csv'); e=pd.read_csv(D+'/experiment_assignment.csv'); s=pd.read_csv(D+'/stores.csv'); k=pd.read_csv(D+'/cost_rider_by_hour.csv')
utc=o.source_system.eq('legacy_pos')
t=pd.to_datetime(o.created_at.str.rstrip('Z'),format='mixed')
o['t']=t.mask(utc,t+pd.Timedelta('5h30min'))
o['city']=o.store_id.map(s.set_index('store_id').city)   # city from the store, not the typed name
u=o.drop(columns=['created_at','source_system']).drop_duplicates(); ndup=len(o)-len(u)
u=u[~u.is_test]
ref=u[u.status=='REFUNDED']; ref=(-ref.set_index(ref.order_id.str.removesuffix('-R')).gmv)
x=u[u.status=='DELIVERED'].copy(); x['ref']=x.order_id.map(ref).fillna(0)
x['night']=x.t.dt.hour<4; p=x[x.t>='2026-09-28'].copy()
p['v']=.22*(p.gmv-p.discount)+p.delivery_fee-p.t.dt.hour.map(k.set_index('hour').rider_cost_per_order)-7
nights=(p.t.max().normalize()-pd.Timestamp('2026-09-28')).days+1
sc=s[s.night_enabled].groupby('city').size()*nights*2300
nv=p[p.night].groupby('city').v.agg(['sum','size'])
print('1',len(x)); g=p.groupby('city'); print('2',(g.gmv.sum()-g.ref.sum()).sort_values(ascending=False).round(2).to_dict())
print('3',round(100*p.night.mean(),2)); print('4',p.groupby('night').gmv.mean().round(2).to_dict())
print('5',(100*p.groupby('night').apply(lambda d:(d.delivered_minutes<=d.promised_minutes).mean(),include_groups=False)).round(2).to_dict())
print('6',round(p[~p.night].v.mean(),2),round((nv['sum'].sum()-sc.sum())/nv['size'].sum(),2))
print('7',((nv['sum']-sc)/nv['size']).sort_values().round(2).to_dict())
c=p[p.night].groupby('customer_id').size(); print('8',round(100*(c>=2).mean(),2))
a=p.groupby('night')[['ref','gmv']].sum(); print('9',(100*a.ref/a.gmv).round(3).to_dict())
print('10',ndup,'11',utc.sum())
n=p[p.night].merge(e,on='customer_id').experiment_group.value_counts()/e.experiment_group.value_counts()
print('12',n.round(4).to_dict(),round(100*(n.free_delivery/n.control-1),2))
