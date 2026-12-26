import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", page_icon="🦉", layout="wide")
NIGHT, DAY, GOOD = "#ff5c6c", "#6c7bff", "#2ec4a6"

@st.cache_data
def load():
    d = pd.read_parquet("dashboard_data.parquet")
    d["week"] = pd.to_datetime(d["week"]).dt.strftime("%Y-%m-%d")
    d["period"] = d.hour_band.str.startswith("1.").map({True: "Night", False: "Day"})
    return d

full = load()
st.title("🦉 Zippto Night Owl")
st.markdown("#### Verdict: night orders **lose money**, and free delivery makes it worse.")
since = full[full.week >= "2026-09-28"]
night = since[since.period == "Night"]
head = st.container()
df = full
st.sidebar.header("Filters")
picks = {}
for col, label in [("city", "City"), ("hour_band", "Hour band"), ("week", "Week starting"),
                   ("experiment_group", "Experiment group")]:
    pick = st.sidebar.multiselect(label, sorted(full[col].unique()), placeholder="All")
    picks[col] = pick
    if pick:
        df = df[df[col].isin(pick)]
st.sidebar.caption("Night delivery launched 28 Sep 2026. Margin includes night store cost; refunds are not deducted.")

h = since
for col in ["city", "week", "experiment_group"]:
    if picks[col]:
        h = h[h[col].isin(picks[col])]
hn, hd = h[h.period == "Night"], h[h.period == "Day"]
money = lambda v: f"{'−' if v < 0 else ''}₹{abs(v):.2f}"
with head:
    st.caption("Headline numbers since launch. They follow the City, Week and Experiment group filters.")
    for c, (label, value) in zip(st.columns(3), [
            ("Night margin per order", money(hn.margin.mean()) if len(hn) else "No data"),
            ("Day margin per order", money(hd.margin.mean()) if len(hd) else "No data"),
            ("Total night margin", money(hn.margin.sum()/1e5) + " lakh" if len(hn) else "No data")]):
        c.metric(label, value, border=True)

def summary(d, by):
    t = d.groupby(by).agg(orders=("gmv", "size"), gmv=("gmv", "sum"), aov=("gmv", "mean"),
                          margin_per_order=("margin", "mean"), on_time_pct=("on_time", "mean"))
    t["on_time_pct"] *= 100
    t["repeat_pct"] = d.groupby([by, "customer_key"]).size().ge(2).groupby(level=0).mean() * 100
    return t.round(2)

def show(fig, title):
    fig.update_layout(title=title, height=380, legend_title_text="", margin=dict(t=50, b=10))
    st.plotly_chart(fig)

overview, drill, exp = st.tabs(["📊 Overview", "🏙️ City and store", "🧪 Free delivery test"])
with overview:
    if df.empty:
        st.warning("No orders match these filters.")
    else:
        k = st.columns(3) + st.columns(3)
        for c, (label, value) in zip(k, [
                ("Orders", f"{len(df):,}"), ("GMV", f"₹{df.gmv.sum()/1e7:.2f} cr"),
                ("Average order value", f"₹{df.gmv.mean():.0f}"),
                ("Margin per order", f"₹{df.margin.mean():.2f}"),
                ("Repeat rate", f"{df.customer_key.value_counts().ge(2).mean():.1%}"),
                ("On-time", f"{df.on_time.mean():.1%}")]):
            c.metric(label, value, border=True)
        a, b = st.columns(2)
        with a:
            cost = 2300 * 16 * 56 / len(night)
            m = night.margin.mean()
            show(go.Figure(go.Waterfall(
                x=["Earned before store cost", "Night store cost", "Margin per order"],
                measure=["relative", "relative", "total"], y=[m + cost, -cost, 0],
                text=[f"₹{m+cost:.2f}", f"−₹{cost:.2f}", f"−₹{abs(m):.2f}"],
                increasing_marker_color=GOOD, decreasing_marker_color=NIGHT, totals_marker_color=NIGHT)),
                "Why a night order loses money (all cities)")
        with b:
            h = summary(df, "hour_band").reset_index()
            h["sign"] = h.margin_per_order.lt(0).map({True: "Loss", False: "Profit"})
            show(px.bar(h, x="hour_band", y="margin_per_order", color="sign", text_auto=".0f",
                        color_discrete_map={"Loss": NIGHT, "Profit": DAY},
                        labels={"hour_band": "", "margin_per_order": "₹"}), "Margin per order by hour band")
        w = df.groupby(["week", "period"]).agg(orders=("gmv", "size"), margin=("margin", "mean")).reset_index()
        a, b = st.columns(2)
        for c, col, title in [(a, "orders", "Weekly orders"), (b, "margin", "Weekly margin per order (₹)")]:
            with c:
                show(px.line(w, x="week", y=col, color="period", markers=True,
                             color_discrete_map={"Night": NIGHT, "Day": DAY},
                             labels={"week": "", col: ""}), title)
with drill:
    if df.empty:
        st.warning("No orders match these filters.")
    else:
        t = summary(df, "city")
        st.dataframe(t)
        city = st.selectbox("Choose a city", t.index)
        d = df[df.city == city]
        s = summary(d, "store_id")
        show(px.bar(s.reset_index(), x="store_id", y="margin_per_order", text_auto=".0f",
                    color_discrete_sequence=[DAY], labels={"store_id": "", "margin_per_order": "₹"}),
             f"Margin per order by store: {city}")
        st.dataframe(s)
        store = st.selectbox("Choose a store", s.index)
        st.dataframe(summary(d[d.store_id == store], "week"))
with exp:
    st.caption("Uses all assigned customers since launch; sidebar filters do not apply here.")
    users = pd.Series({"control": 20902, "free_delivery": 21098})
    x = night[night.experiment_group.isin(users.index)]
    w = x.groupby(["week", "experiment_group"]).size().unstack() / users
    lift = 100 * (w.free_delivery / w.control - 1)
    for c, (label, value) in zip(st.columns(3), [
            ("Night orders per user", "+14.85%"), ("Lift in week 1 → week 8", f"{lift.iloc[0]:.0f}% → {abs(lift.iloc[-1]):.0f}%"),
            ("Margin per user (all orders)", "−₹7.47")]):
        c.metric(label, value, border=True)
    fig = px.bar(x=[f"Week {i}" for i in range(1, len(lift) + 1)], y=lift.values, text_auto=".0f",
                 color_discrete_sequence=[NIGHT], labels={"x": "", "y": "Lift %"})
    show(fig, "The extra night orders faded away")
    st.info("Margin effect: 95% CI −₹13.77 to −₹1.16 per user, before night store cost. "
            "Recommendation: stop free delivery at night.")
