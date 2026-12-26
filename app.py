import pandas as pd, streamlit as st
from pathlib import Path
st.set_page_config(page_title='Zippto Night Owl', layout='wide')
HERE = Path(__file__).parent
DATA = HERE/'data' if (HERE/'data'/'orders_clean.csv.gz').exists() else HERE

@st.cache_data
def load():
    o = pd.read_csv(DATA/'orders_clean.csv.gz', parse_dates=['order_date'])
    s = pd.read_csv(DATA/'store_nights.csv', parse_dates=['order_date'])
    s['alloc'] = s.store_cost / s.orders.where(s.orders > 0)
    o = o.merge(s[['store_id','order_date','alloc']], on=['store_id','order_date'], how='left')
    o['store_cost'] = o.alloc.where(o.period == 'night', 0).fillna(0)
    o['margin'] = o.net_revenue - o.rider_cost - o.packaging_cost - o.store_cost
    o['band'] = pd.cut(o.hour, [-1,3,7,11,15,19,23], labels=['00-04','04-08','08-12','12-16','16-20','20-24']).astype(str)
    o['group'] = o.experiment_group
    return o

def kpis(d):
    if d.empty: return dict(orders=0)
    per_customer = d.groupby('customer_id').size()
    return dict(orders=len(d), gmv=d.gmv.sum(), aov=d.gmv.mean(), margin=d.margin.mean(),
                margin_after_refunds=(d.margin - d.refund).mean(),
                repeat=100*(per_customer >= 2).mean(), on_time=100*d.on_time.mean())

def table(d, by):
    g = d.groupby(by)
    t = g.agg(orders=('gmv','size'), gmv=('gmv','sum'), aov=('gmv','mean'), margin_per_order=('margin','mean'), on_time_pct=('on_time','mean'))
    t['on_time_pct'] *= 100
    c = d.groupby([by,'customer_id']).size()
    t['repeat_pct'] = (c >= 2).groupby(level=0).mean()*100
    return t.round(2)

o = load()
st.title('Zippto Night Owl: should night delivery stay?')
def pick(label, col):
    opts = sorted(o[col].unique())
    return st.sidebar.multiselect(label, opts, default=opts)
city, band, group = pick('City','city'), pick('Hour band (IST)','band'), pick('Experiment group','group')
lo, hi = st.sidebar.slider('Week (launch = week 9)', 1, 16, (9, 16))
d = o[o.city.isin(city) & o.band.isin(band) & o.group.isin(group) & o.week.between(lo, hi)]
if d.empty:
    st.warning('No orders match these filters.'); st.stop()
k = kpis(d)
a = st.columns(4); b = st.columns(3)
a[0].metric('Delivered orders', f"{k['orders']:,}")
a[1].metric('GMV', f"₹{k['gmv']/1e5:,.1f} L")
a[2].metric('AOV', f"₹{k['aov']:,.0f}")
a[3].metric('Margin per order', f"₹{k['margin']:,.1f}", help='22% of (GMV - discount) + fee - rider - packaging - night store cost. Refunds not deducted.')
b[0].metric('Margin after refunds', f"₹{k['margin_after_refunds']:,.1f}", help='Deducts the full refunded GMV (conservative view).')
b[1].metric('Repeat rate', f"{k['repeat']:.1f}%", help='Customers with 2+ orders within the current filter.')
b[2].metric('On-time', f"{k['on_time']:.1f}%")

st.subheader('Weekly trend')
w = table(d, 'week')
c1, c2 = st.columns(2)
c1.caption('Orders'); c1.line_chart(w.orders)
c2.caption('Margin per order (Rs)'); c2.line_chart(w.margin_per_order)

st.subheader('Compare')
by = st.radio('Break down by', ['city','band','group','period'], horizontal=True)
t = table(d, by)
st.bar_chart(t.margin_per_order)
st.dataframe(t, use_container_width=True)

st.subheader('Drill down: city → store → day')
c = st.selectbox('City', sorted(d.city.unique()))
dc = d[d.city == c]
st.dataframe(table(dc, 'store_id'), use_container_width=True)
s = st.selectbox('Store', sorted(dc.store_id.unique()))
st.dataframe(table(dc[dc.store_id == s], 'order_date'), use_container_width=True)
st.caption('Night store cost is spread over all of a store-night\'s orders, so filters do not change the per-order allocation.')
