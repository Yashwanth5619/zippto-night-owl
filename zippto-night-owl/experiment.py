import pandas as pd, numpy as np, json
from scipy import stats
o=pd.read_parquet('data/orders_clean.parquet'); a=pd.read_parquet('data/assignment.parquet')
c=pd.read_csv('data/raw/customers.csv',parse_dates=['signup_date'])
a=a.merge(c,on='customer_id'); a=a.set_index('customer_id')
o['var_cm']=o.cm+o.store_cost
pre,post=o[~o.since_launch],o[o.since_launch]; night=post[post.night]; day=post[~post.night]
u=a[['experiment_group']].copy()
def add(n,s): u[n]=s.reindex(u.index).fillna(0)
add('pre_orders',pre.groupby('customer_id').size()); add('pre_gmv',pre.groupby('customer_id').gmv.sum())
add('night_orders',night.groupby('customer_id').size()); add('day_orders',day.groupby('customer_id').size()); add('orders',post.groupby('customer_id').size())
add('night_gmv',night.groupby('customer_id').gmv.sum()); add('gmv',post.groupby('customer_id').gmv.sum())
add('night_margin',night.groupby('customer_id').var_cm.sum()); add('total_margin',post.groupby('customer_id').var_cm.sum())
u['night_conv']=(u.night_orders>0).astype(float); u['any_conv']=(u.orders>0).astype(float); u['pre_active']=(u.pre_orders>0).astype(float)
u['tenure_days']=(pd.Timestamp('2026-09-28')-a.signup_date).dt.days
F=u[u.experiment_group=='free_delivery']; C=u[u.experiment_group=='control']
def diff(f,c):
    d=f.mean()-c.mean(); se=np.sqrt(f.var()/len(f)+c.var()/len(c))
    return dict(free=f.mean(),control=c.mean(),diff=d,lo=d-1.96*se,hi=d+1.96*se,p=2*stats.norm.sf(abs(d/se)),lift=100*d/c.mean() if c.mean() else np.nan)
def ratio(num,den):  # per-order metric, clustered by user (delta method)
    r=[]
    for g in (F,C):
        x,y=g[num],g[den]; m=x.sum()/y.sum(); r.append((m,((x-m*y).var()/len(g))/y.mean()**2))
    d=r[0][0]-r[1][0]; se=np.sqrt(r[0][1]+r[1][1])
    return dict(free=r[0][0],control=r[1][0],diff=d,lo=d-1.96*se,hi=d+1.96*se,p=2*stats.norm.sf(abs(d/se)),lift=100*d/r[1][0])
bal={k:diff(F[k],C[k]) for k in ['pre_orders','pre_gmv','pre_active','tenure_days']}
city=pd.crosstab(a.city,a.experiment_group)
bal_city_p=stats.chi2_contingency(city).pvalue
srm_p=stats.chisquare([len(F),len(C)]).pvalue
eff={'Night conversion (share of users)':diff(F.night_conv,C.night_conv),
'Any-order conversion':diff(F.any_conv,C.any_conv),
'Night orders per user':diff(F.night_orders,C.night_orders),
'Day orders per user':diff(F.day_orders,C.day_orders),
'All orders per user':diff(F.orders,C.orders),
'Night AOV (Rs)':ratio('night_gmv','night_orders'),
'All-hours AOV (Rs)':ratio('gmv','orders'),
'Night variable margin per night order (Rs)':ratio('night_margin','night_orders'),
'Night variable margin per user (Rs)':diff(F.night_margin,C.night_margin),
'Total variable margin per user (Rs)':diff(F.total_margin,C.total_margin)}
wk=[]
for i,(w,g) in enumerate(night.groupby('week'),1):
    s=g.groupby('customer_id').size().reindex(u.index).fillna(0)
    r=diff(s[u.experiment_group=='free_delivery'],s[u.experiment_group=='control'])
    r.update(week=i,start=str(w)[:10],lift_lo=100*r['lo']/r['control'],lift_hi=100*r['hi']/r['control']); wk.append(r)
W=pd.DataFrame(wk); slope=stats.linregress(W.week,W.lift)
# bonus 1: night adopters' day behaviour
ad=u.night_orders>0
b1=u.groupby(ad)[['pre_orders','day_orders']].mean()
# bonus 2: forecast
nw=night.groupby(['week','city']).size().unstack()
def fc(train,h,kind):
    x=np.arange(len(train))
    if kind=='mean4': return np.repeat(train[-4:].mean(),h)
    s,i=np.polyfit(x[-4:],train[-4:],1); return i+s*np.arange(len(train),len(train)+h)
tot=nw.sum(axis=1).values.astype(float)
bt={k:float(np.mean(np.abs(fc(tot[:-2],2,k)-tot[-2:])/tot[-2:])*100) for k in ['mean4','trend4']}
best=min(bt,key=bt.get)
fut=pd.date_range(pd.to_datetime(nw.index[-1])+pd.Timedelta(days=7),periods=4,freq='7D')
F4=pd.DataFrame({c_:fc(nw[c_].values.astype(float),4,best).round() for c_ in nw.columns},index=fut.strftime('%Y-%m-%d'))
F4['Total']=F4.sum(axis=1)
pd.DataFrame(eff).T.to_csv('outputs/experiment_effects.csv'); W.to_csv('outputs/experiment_weekly.csv',index=False); F4.to_csv('outputs/night_forecast.csv')
json.dump(dict(n_free=len(F),n_ctrl=len(C),srm_p=srm_p,city_p=bal_city_p,balance=bal,effects=eff,weekly=wk,slope=slope.slope,slope_p=slope.pvalue,
 adopters={str(k):v for k,v in b1.to_dict('index').items()},n_adopt=int(ad.sum()),backtest=bt,method=best,forecast=F4.to_dict('index'),history=nw.sum(axis=1).tolist()),open('outputs/experiment.json','w'),indent=1,default=float)
