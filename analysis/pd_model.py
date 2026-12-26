"""Builds a simple PD model, checks how well it ranks risk, and works out profit at different cutoffs.

It reads the Parquet from ingest/clean_loans.py and only uses 36-month loans issued up to Dec 2015,
since all of those have finished by the 2018 cut-off. Trained on 2007-2013, tested on 2014-2015.

Usage:
    python analysis/pd_model.py --loans data/clean/loans --out data/model
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, roc_curve
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

NUM = ["loan_amnt", "annual_inc", "dti", "fico_range_low", "revol_util", "inq_last_6mths",
       "delinq_2yrs", "open_acc", "pub_rec", "total_acc", "emp_years"]
CAT = ["home_ownership", "purpose", "verification_status"]   # no grade or int_rate: that's Lending Club's own score
FUNDING_RATE, AVG_LIFE_YEARS = 0.05, 1.5                       # rough assumptions, explained in the README


def load(path):
    cols = NUM + CAT + ["issue_date", "term_months", "is_matured", "is_default", "funded_amnt", "int_rate",
                        "grade", "total_rec_prncp", "recoveries"]
    df = pd.read_parquet(path, columns=cols)
    df["issue_date"] = pd.to_datetime(df["issue_date"])
    df = df[(df.term_months == 36) & (df.is_matured == 1) & (df.issue_date < "2016-01-01")].copy()
    df["lgd"] = np.where(df.is_default == 1,
                         (1 - (df.total_rec_prncp + df.recoveries) / df.funded_amnt).clip(0, 1), np.nan)
    return df


def ks(y, p):
    fpr, tpr, _ = roc_curve(y, p)
    return float(np.max(tpr - fpr))


def profit(df, pd_col):
    """Rough profit per loan: what the model expects, and what actually happened."""
    margin = df.funded_amnt * AVG_LIFE_YEARS * (df.int_rate / 100 - FUNDING_RATE)
    expected = (1 - df[pd_col]) * margin - df[pd_col] * df.lgd_est * df.funded_amnt
    realised = np.where(df.is_default == 1, -df.lgd * df.funded_amnt, margin)
    return expected, realised


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--loans", default="data/clean/loans")
    ap.add_argument("--out", default="data/model")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    df = load(a.loans)
    train, test = df[df.issue_date < "2014-01-01"], df[df.issue_date >= "2014-01-01"].copy()

    pre = ColumnTransformer([
        ("num", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), NUM),
        ("cat", make_pipeline(SimpleImputer(strategy="most_frequent"),
                              OneHotEncoder(handle_unknown="ignore", min_frequency=0.01)), CAT)])
    model = make_pipeline(pre, LogisticRegression(max_iter=1000))
    model.fit(train[NUM + CAT], train.is_default)
    test["pd"] = model.predict_proba(test[NUM + CAT])[:, 1]

    auc = roc_auc_score(test.is_default, test.pd)
    metrics = {"train_loans": len(train), "test_loans": len(test),
               "test_default_rate": round(test.is_default.mean(), 4),
               "auc": round(auc, 4), "gini": round(2 * auc - 1, 4), "ks": round(ks(test.is_default, test.pd), 4)}

    test["decile"] = pd.qcut(test.pd.rank(method="first"), 10, labels=range(1, 11))
    calib = (test.groupby("decile", observed=True)
             .agg(loans=("pd", "size"), avg_pd=("pd", "mean"), default_rate=("is_default", "mean")).round(4))

    lgd_by_grade = train.groupby("grade").lgd.mean()
    test["lgd_est"] = test.grade.map(lgd_by_grade).fillna(train.lgd.mean())
    test["exp_profit"], test["real_profit"] = profit(test, "pd")

    rows = []
    for c in np.round(np.arange(0.05, 0.41, 0.01), 2):
        ok = test.pd < c
        rows.append({"pd_cutoff": c, "approval_rate": ok.mean(), "default_rate": test.is_default[ok].mean(),
                     "expected_profit": test.exp_profit[ok].sum(), "realised_profit": test.real_profit[ok].sum()})
    cut = pd.DataFrame(rows).round(4)
    best = cut.loc[cut.realised_profit.idxmax()]
    metrics |= {"best_cutoff": float(best.pd_cutoff), "best_cutoff_approval_rate": float(best.approval_rate),
                "approve_all_realised_profit": float(test.real_profit.sum()),
                "best_cutoff_realised_profit": float(best.realised_profit)}

    calib.to_csv(f"{a.out}/calibration_deciles.csv")
    cut.to_csv(f"{a.out}/cutoff_economics.csv", index=False)
    test[["grade", "funded_amnt", "int_rate", "pd", "lgd_est", "is_default", "lgd", "exp_profit",
          "real_profit"]].to_parquet(f"{a.out}/scored_test.parquet", index=False)
    json.dump(metrics, open(f"{a.out}/metrics.json", "w"), indent=2)
    print(json.dumps(metrics, indent=2))
    print(calib)


if __name__ == "__main__":
    main()
