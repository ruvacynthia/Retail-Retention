"""Who Should Get the Retention Offer?  (Streamlit app)

Run locally from the project folder:
    streamlit run app/app.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import altair as alt
import streamlit as st

st.set_page_config(page_title="Retention Targeting", page_icon="📉", layout="wide")

DATA = Path(__file__).resolve().parent / "data" / "customers.parquet"


@st.cache_data
def load():
    return pd.read_parquet(DATA)


df = load()
lost_total = df.loc[df.churned == 1, "value_90d"].sum()


def top_flag(score, share):
    """True for the `share` of customers with the highest score."""
    k = int(round(share * len(score)))
    flag = np.zeros(len(score), dtype=bool)
    flag[np.argsort(-score.to_numpy())[:k]] = True
    return flag


def evaluate(flag, cost, save_rate):
    hit = flag & (df.churned == 1).to_numpy()
    reached = df.loc[hit, "value_90d"].sum()
    return {"contacted": int(flag.sum()),
            "churners_reached": int(hit.sum()),
            "revenue_reached": reached,
            "share_lost_revenue": reached / lost_total,
            "net_value": save_rate * reached - cost * flag.sum()}


# ---------------- Sidebar: the business inputs ----------------
st.sidebar.header("Campaign settings")
budget = st.sidebar.slider("Customers to contact (%)", 1, 100, 10) / 100
cost = st.sidebar.number_input("Cost per offer (£)", min_value=0.0, value=20.0, step=5.0)
save_rate = st.sidebar.slider("Save rate: share of reached churners kept (%)", 1, 100, 10) / 100
st.sidebar.caption("Cost and save rate are assumptions. In practice, an A/B test would measure the real save rate.")

# ---------------- Header ----------------
st.title("Who should get the retention offer?")
st.markdown(
    "An online retailer has a fixed retention budget. This app ranks customers by "
    "**expected revenue at risk = churn probability × customer value**, and shows what each budget would achieve. "
    "Results are measured on a held-out test year (Sep–Dec 2011), where we know who actually churned.")

target = top_flag(df.revenue_at_risk, budget)
res = evaluate(target, cost, save_rate)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Customers contacted", f"{res['contacted']:,}")
c2.metric("Churners reached", f"{res['churners_reached']:,}")
c3.metric("Share of lost revenue reached", f"{res['share_lost_revenue']:.0%}")
c4.metric("Net value of campaign", f"£{res['net_value']:,.0f}",
          delta="profitable" if res["net_value"] > 0 else "loses money",
          delta_color="normal" if res["net_value"] > 0 else "inverse")

tab1, tab2, tab3 = st.tabs(["📊 Compare strategies", "🎯 Target list", "🔍 What drives churn"])

# ---------------- Tab 1: strategy comparison ----------------
with tab1:
    strategies = {
        "Risk × value (model)": df.revenue_at_risk,
        "Highest churn risk (model)": df.churn_prob,
        "Highest spenders": df.value_90d,
        # RFM without a model: At Risk first, then Hibernating, then everyone else (random order within a segment)
        "RFM segments (no model)": df.segment.map({"At Risk": 2, "Hibernating": 1}).fillna(0)
                                   + np.random.default_rng(0).random(len(df)) * 0.5,
    }
    rows = [{"strategy": name, **evaluate(top_flag(s, budget), cost, save_rate)} for name, s in strategies.items()]
    comp = pd.DataFrame(rows)

    left, right = st.columns(2)
    with left:
        st.subheader("Share of lost revenue reached")
        st.caption(f"Every strategy contacts the same {budget:.0%} of customers.")
        st.altair_chart(
            alt.Chart(comp).mark_bar().encode(
                x=alt.X("share_lost_revenue:Q", axis=alt.Axis(format="%"), title=None),
                y=alt.Y("strategy:N", sort="-x", title=None, axis=alt.Axis(labelLimit=260)),
                color=alt.condition(alt.datum.strategy == "Risk × value (model)",
                                    alt.value("#2e7d32"), alt.value("#9e9e9e")),
                tooltip=["strategy", alt.Tooltip("share_lost_revenue:Q", format=".0%"), "churners_reached"]),
            width="stretch")

    with right:
        st.subheader("Net value by budget size")
        shares = np.linspace(0.01, 1.0, 50)
        curve = pd.DataFrame({
            "budget": shares,
            "net_value": [evaluate(top_flag(df.revenue_at_risk, s), cost, save_rate)["net_value"] for s in shares]})
        best = curve.loc[curve.net_value.idxmax()]
        line = alt.Chart(curve).mark_line(color="#2e7d32").encode(
            x=alt.X("budget:Q", axis=alt.Axis(format="%"), title="Customers contacted"),
            y=alt.Y("net_value:Q", title="Net value (£)"))
        now = alt.Chart(pd.DataFrame({"budget": [budget]})).mark_rule(color="black", strokeDash=[4, 4]).encode(x="budget:Q")
        zero = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color="#c62828").encode(y="y:Q")
        st.altair_chart(line + now + zero, width="stretch")
        st.caption(f"Dashed line = your budget. With these settings, the best budget is about "
                   f"**{best.budget:.0%}** of customers (net value £{best.net_value:,.0f}).")

    st.info("**Key insight:** targeting by churn risk alone finds many churners, but most are low-value "
            "one-time buyers. Combining risk with value protects far more revenue for the same budget.")

# ---------------- Tab 2: target list ----------------
with tab2:
    st.subheader(f"Top {res['contacted']:,} customers to contact")
    show = (df[target].sort_values("revenue_at_risk", ascending=False)
            [["customer_id", "segment", "churn_prob", "value_90d", "revenue_at_risk",
              "recency_days", "frequency", "active_months"]]
            .rename(columns={"churn_prob": "churn probability", "value_90d": "90-day value (£)",
                             "revenue_at_risk": "revenue at risk (£)", "recency_days": "days since last order",
                             "frequency": "orders", "active_months": "active months"}))
    st.dataframe(show.style.format({"churn probability": "{:.0%}", "90-day value (£)": "£{:,.0f}",
                                    "revenue at risk (£)": "£{:,.0f}"}),
                 width="stretch", hide_index=True)
    st.download_button("Download list (CSV)", show.to_csv(index=False), "retention_target_list.csv", "text/csv")

# ---------------- Tab 3: churn drivers ----------------
with tab3:
    st.markdown("The model's top drivers (confirmed by SHAP and logistic regression). "
                "The charts show the **actual churn rate** in the test year for each group.")

    def churn_by(col, bins, labels, title):
        tmp = df.assign(group=pd.cut(df[col], bins=bins, labels=labels))
        g = tmp.groupby("group", observed=True).agg(churn_rate=("churned", "mean"),
                                                    customers=("churned", "size")).reset_index()
        return alt.Chart(g, title=title).mark_bar(color="#c0504d").encode(
            x=alt.X("group:N", sort=labels, title=None),
            y=alt.Y("churn_rate:Q", axis=alt.Axis(format="%"), title="Churn rate"),
            tooltip=["group", alt.Tooltip("churn_rate:Q", format=".0%"), "customers"])

    a, b, c = st.columns(3)
    a.altair_chart(churn_by("active_months", [0, 1, 2, 4, 6, 12], ["1", "2", "3-4", "5-6", "7+"],
                            "1. Months with a purchase"), width="stretch")
    b.altair_chart(churn_by("distinct_products", [0, 5, 20, 50, 100, 10_000], ["1-5", "6-20", "21-50", "51-100", "100+"],
                            "2. Different products bought"), width="stretch")
    c.altair_chart(churn_by("recency_days", [-1, 30, 60, 90, 180, 270], ["0-30", "31-60", "61-90", "91-180", "181-270"],
                            "3. Days since last order"), width="stretch")
    st.success("**What to do about it:** build buying habits early. Encourage a second and third purchase "
               "in different months and cross-sell new product types, rather than waiting to win customers back "
               "after they go quiet.")

st.divider()
st.caption("Data: UCI Online Retail II (CC BY 4.0). Customer value = past 270-day spend ÷ 3. "
           "Model: logistic regression trained on 2010, tested on 2011. "
           "Built by Cynthia Mabika · [GitHub](https://github.com/ruvacynthia)")
