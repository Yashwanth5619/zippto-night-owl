import duckdb, json, pandas as pd
con=duckdb.connect()
con.execute(open('sql/01_clean.sql').read())
ans={}
for block in open('sql/02_questions.sql').read().split('-- Q')[1:]:
    head,sql=block.split('\n',1); n=int(head.split()[0])
    df=con.execute(sql).df(); ans[n]={'title':head.split(' ',1)[1],'sql':sql.strip(),'result':df.to_dict('records')}
    print(n,ans[n]['result'])
json.dump(ans,open('outputs/answers.json','w'),indent=1,default=str)
con.execute("COPY orders_clean TO 'data/orders_clean.parquet' (FORMAT parquet, COMPRESSION zstd)")
con.execute("COPY assignment TO 'data/assignment.parquet' (FORMAT parquet)")
for t in ['raw','dedup','no_test','orders_clean']: print(t,con.execute(f'select count(*) from {t}').fetchone()[0])
print(con.execute("select count(*) from refunds r anti join orders_clean o using(order_id)").fetchone(), con.execute("select status,is_test,count(*) from dedup group by all order by all").fetchall())
print(con.execute("select (select count(*) from std where is_test), (select count(*) from dedup where is_test), (select count(*) from std where city is null), (select count(*) from raw where city not in ('Mumbai','Bengaluru','Gurugram','Hyderabad')), (select count(*) from raw where status='REFUNDED')").fetchone())
print(con.execute("select min(ts_ist),max(ts_ist),count(distinct ts_ist::date) filter(night),count(distinct (store_id,ts_ist::date)) filter(night) from orders_clean").fetchone())
print(con.execute("select city,hour_band,count(*) n,round(avg(gmv),1) aov,round(avg(net_revenue),1) nr,round(avg(store_cost),1) sc,round(avg(cm),2) cm from orders_clean where since_launch group by all order by 2,1").df().to_string())
print(con.execute("select night,round(avg(cm),2) cm,round(avg(cm-0.22*refund),2) cm_ref_margin,round(avg(cm-refund),2) cm_ref_full,round(avg(cm+store_cost),2) pre_store,round(avg(net_revenue),2),round(avg(store_cost),2), count(*) from orders_clean where since_launch group by 1").df().to_string())
