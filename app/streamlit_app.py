"""Move the PD cutoff and see what happens to approvals and profit.
Run analysis/pd_model.py first, then: streamlit run app/streamlit_app.py"""
import pandas as pd
import streamlit as st

df = pd.read_parquet("data/model/scored_test.parquet")
cut = pd.read_csv("data/model/cutoff_economics.csv")

st.title("Approval cutoff simulator")
st.caption(f"Holdout: {len(df):,} 36-month loans issued 2014-2015. Profit is a rough estimate (see the README).")

c = st.slider("Approve loans with PD below", 0.05, 0.40, 0.20, 0.01)
ok = df.pd < c
k = st.columns(4)
k[0].metric("Approval rate", f"{ok.mean():.1%}")
k[1].metric("Default rate (approved)", f"{df.is_default[ok].mean():.1%}")
k[2].metric("Expected profit", f"${df.exp_profit[ok].sum() / 1e6:,.1f}M")
k[3].metric("Realised profit", f"${df.real_profit[ok].sum() / 1e6:,.1f}M")

best = cut.loc[cut.realised_profit.idxmax()]
st.line_chart(cut.set_index("pd_cutoff")[["expected_profit", "realised_profit"]])
st.write(f"Realised profit peaks at a PD cutoff of **{best.pd_cutoff:.2f}** "
         f"(approval rate {best.approval_rate:.1%}).")
st.dataframe(df[ok].groupby("grade").agg(loans=("pd", "size"), avg_pd=("pd", "mean"),
                                         default_rate=("is_default", "mean")).round(3))
