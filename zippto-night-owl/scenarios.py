import pandas as pd, numpy as np, json, statsmodels.formula.api as smf
o=pd.read_parquet('data/orders_clean.parquet'); a=pd.read_parquet('data/assignment.parquet').merge(pd.read_csv('data/raw/customers.csv',parse_dates=['signup_date']),on='customer_id').set_index('customer_id')
o['var']=o.cm+o.store_cost
p=o[o.since_launch]; n=p[p.night]; pre=o[~o.since_launch]
for name,s in [('night_orders',n.groupby('customer_id').size()),('margin',p.groupby('customer_id')['var'].sum()),('pre_orders',pre.groupby('customer_id').size())]:
    a[name]=s.reindex(a.index).fillna(0)
a['tenure']=(pd.Timestamp('2026-09-28')-a.signup_date).dt.days; a['pre_active']=(a.pre_orders>0).astype(int); a['free']=(a.experiment_group=='free_delivery').astype(int)
out={}
for y in ['night_orders','margin']:
    m=smf.ols(f'{y} ~ free + pre_orders + pre_active + tenure + C(city)',a).fit(cov_type='HC1')
    out['adj_'+y]=dict(diff=m.params['free'],lo=m.conf_int().loc['free',0],hi=m.conf_int().loc['free',1],p=m.pvalues['free'])
ctrl=n[n.grp=='control']; v=ctrl['var'].mean(); out['ctrl_var']=v
rows={}
for city,g in n.groupby('city'):
    k=len(g); c=ctrl[ctrl.city==city]['var'].mean()
    ctrl_share=len(ctrl[ctrl.city==city])/(a[a.free==0].city==city).sum()
    k_fee=ctrl_share*(a.city==city).sum()   # demand if every user pays Rs25 (control behaviour)
    rows[city]=dict(orders=k,per_store_night=k/224,cm=g.cm.mean(),total=g.cm.sum(),
      fee_orders=k_fee,fee_cm=c-2300*224/k_fee,breakeven=2300/c,two_store_cm=c-2300*112/k_fee)
out['cities']=rows
out['hours']=n.groupby('hr').agg(orders=('var','size'),var=('var','mean')).to_dict('index')
out['week8']=n[(n.week==n.week.max())].groupby('grp').size().to_dict()
json.dump(out,open('outputs/scenarios.json','w'),indent=1,default=float)
print(pd.DataFrame(rows).T.round(2)); print({k:out[k] for k in ['adj_night_orders','adj_margin','ctrl_var','hours','week8']})
