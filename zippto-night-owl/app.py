import pandas as pd, streamlit as st
st.set_page_config(page_title="Zippto Night Owl", page_icon="🌙", layout="wide")

@st.cache_data
def load():
    d = pd.read_parquet(__file__.replace("app.py", "data/orders_clean.parquet"))
    d["week"] = pd.to_datetime(d.week).dt.strftime("%Y-%m-%d")
    d["on_time"] = (d.delivered_minutes <= d.promised_minutes).astype(int)
    return d

df = load()
st.title("🌙 Zippto Night Owl: do late nights pay?")
s = st.sidebar
def pick(label, col, default=None):
    opts = sorted(df[col].dropna().unique())
    return s.multiselect(label, opts, default=default or [], help="Empty = all") or opts
weeks = sorted(df.week.unique())
w0, w1 = s.select_slider("Weeks (week starting)", weeks, value=("2026-09-28", weeks[-1]))
city = pick("City", "city"); band = pick("Hour band", "hour_band"); grp = pick("Experiment group", "grp")
f = df[df.week.between(w0, w1) & df.city.isin(city) & df.hour_band.isin(band) & df.grp.isin(grp)]
if f.empty:
    st.warning("No orders match these filters."); st.stop()

def kpis(x):
    n = x.groupby("customer_id").size()
    return {"Orders": len(x), "GMV (₹)": x.gmv.sum(), "AOV (₹)": x.gmv.mean(),
            "Margin / order (₹)": x.cm.mean(), "Repeat rate %": 100 * (n >= 2).mean(), "On-time %": 100 * x.on_time.mean()}
k = kpis(f)
for col, (name, v) in zip(st.columns(6), k.items()):
    col.metric(name, f"{v/1e7:.2f} Cr" if name == "GMV (₹)" else f"{v:,.0f}" if name == "Orders" else f"{v:,.1f}")
st.caption("Margin = 22% × (GMV − discount) + delivery fee − rider − packaging − night store cost (allocated per night order by city). "
           "Refunds are not deducted. Repeat rate = share of customers in the selection with 2+ orders.")

def table(x, by):
    return pd.DataFrame({key: kpis(g) for key, g in x.groupby(by)}).T.round(1)

t1, t2, t3 = st.tabs(["Weekly trend", "City × hour band", "Drill-down"])
with t1:
    m = st.selectbox("Metric", list(k))
    by = st.radio("Split by", ["grp", "city", "hour_band"], horizontal=True,
                  format_func={"grp": "Experiment group", "city": "City", "hour_band": "Hour band"}.get)
    st.line_chart(pd.DataFrame({key: {w: kpis(g)[m] for w, g in x.groupby("week")} for key, x in f.groupby(by)}))
with t2:
    st.subheader("Contribution margin per order (₹)")
    st.dataframe(f.pivot_table(index="city", columns="hour_band", values="cm").round(1), width="stretch")
    st.dataframe(table(f, "hour_band"), width="stretch")
with t3:
    st.dataframe(table(f, "city"), width="stretch")
    c = st.selectbox("City → stores", sorted(f.city.unique()))
    fc = f[f.city == c]
    st.dataframe(table(fc, "store_id"), width="stretch")
    sid = st.selectbox("Store → orders", sorted(fc.store_id.unique()))
    st.dataframe(fc[fc.store_id == sid].sort_values("ts_ist", ascending=False).head(500)[
        ["order_id", "ts_ist", "grp", "gmv", "discount", "delivery_fee", "delivered_minutes", "promised_minutes", "cm"]],
        hide_index=True, width="stretch")
