import pandas as pd
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")

@st.cache_data
def load():
    return pd.read_parquet("dashboard_data.parquet")

df = load()
st.title("Zippto Night Owl: do late-night orders make money?")

for col, label in [("city", "City"), ("hour_band", "Hour band"), ("week", "Week starting"),
                   ("experiment_group", "Experiment group")]:
    pick = st.sidebar.multiselect(label, sorted(df[col].unique()), placeholder="All")
    if pick:
        df = df[df[col].isin(pick)]
st.sidebar.caption("Night delivery launched 28 Sep 2026. Margin includes night store cost since launch; "
                   "refunds are not deducted.")
if df.empty:
    st.warning("No orders match these filters.")
    st.stop()

k = st.columns(6)
k[0].metric("Orders", f"{len(df):,}")
k[1].metric("GMV", f"₹{df.gmv.sum()/1e7:.2f} cr")
k[2].metric("AOV", f"₹{df.gmv.mean():.0f}")
k[3].metric("Margin / order", f"₹{df.margin.mean():.2f}")
k[4].metric("Repeat rate", f"{(df.customer_key.value_counts() >= 2).mean():.1%}")
k[5].metric("On-time", f"{df.on_time.mean():.1%}")

def summary(by):
    g = df.groupby(by)
    t = g.agg(orders=("gmv", "size"), gmv=("gmv", "sum"), aov=("gmv", "mean"),
              margin_per_order=("margin", "mean"), on_time_pct=("on_time", "mean"))
    t["on_time_pct"] *= 100
    repeat = df.groupby([by, "customer_key"]).size().ge(2).groupby(level=0).mean() * 100
    t["repeat_pct"] = repeat
    return t.round(2)

st.subheader("Margin per order by hour band")
st.bar_chart(summary("hour_band")["margin_per_order"])
st.subheader("Weekly orders")
st.line_chart(df.groupby(["week", "hour_band"]).size().unstack())
st.subheader("Weekly margin per order")
st.line_chart(df.groupby(["week", "hour_band"]).margin.mean().unstack())

st.subheader("Drill down: city → store → week")
st.dataframe(summary("city"))
city = st.selectbox("Choose a city", sorted(df.city.unique()))
df = df[df.city == city]
st.dataframe(summary("store_id"))
store = st.selectbox("Choose a store", sorted(df.store_id.unique()))
df = df[df.store_id == store]
st.dataframe(summary("week"))
