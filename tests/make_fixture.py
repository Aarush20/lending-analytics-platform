"""Makes a small FAKE dataset shaped like the Lending Club files, just to check the code runs.
Nothing in the README comes from this."""
import numpy as np
import pandas as pd

rng = np.random.default_rng(0)
n = 4000
issue = pd.to_datetime(rng.choice(pd.date_range("2010-01-01", "2015-12-01", freq="MS"), n))
fico = rng.integers(640, 820, n)
p = 1 / (1 + np.exp((fico - 690) / 25))
default = rng.random(n) < p * 0.5
grade = np.array(list("ABCDEFG"))[np.clip((820 - fico) // 26, 0, 6)]
funded = rng.integers(10, 350, n) * 100
acc = pd.DataFrame({
    "id": np.arange(1, n + 1), "loan_amnt": funded, "funded_amnt": funded,
    "term": rng.choice([" 36 months", " 60 months"], n, p=[0.8, 0.2]),
    "int_rate": (6 + (820 - fico) / 8).round(2), "installment": (funded / 30).round(2), "grade": grade,
    "sub_grade": [g + "1" for g in grade], "emp_length": rng.choice(["< 1 year", "3 years", "10+ years"], n),
    "home_ownership": rng.choice(["RENT", "MORTGAGE", "OWN"], n), "annual_inc": rng.integers(20, 200, n) * 1000,
    "verification_status": rng.choice(["Verified", "Not Verified"], n), "issue_d": issue.strftime("%b-%Y"),
    "loan_status": np.where(default, "Charged Off", "Fully Paid"), "purpose": rng.choice(["debt_consolidation", "credit_card", "other"], n),
    "addr_state": rng.choice(["CA", "NY", "TX"], n), "dti": rng.uniform(0, 35, n).round(2),
    "delinq_2yrs": rng.integers(0, 3, n), "fico_range_low": fico, "fico_range_high": fico + 4,
    "inq_last_6mths": rng.integers(0, 5, n), "open_acc": rng.integers(2, 20, n), "pub_rec": rng.integers(0, 2, n),
    "revol_bal": rng.integers(0, 40000, n), "revol_util": [f"{x:.1f}%" for x in rng.uniform(0, 100, n)],
    "total_acc": rng.integers(5, 40, n),
    "total_rec_prncp": np.where(default, funded * rng.uniform(0.1, 0.6, n), funded).round(2),
    "recoveries": np.where(default, funded * 0.05, 0).round(2),
    "last_pymnt_d": (issue + pd.to_timedelta(rng.integers(30, 900, n), "D")).strftime("%b-%Y"),
    "application_type": "Individual"})
acc.to_csv("tests/fixtures/accepted_sample.csv", index=False)
rej = pd.DataFrame({"Amount Requested": rng.integers(1, 40, 3000) * 1000,
                    "Application Date": rng.choice(pd.date_range("2010-01-01", "2015-12-31"), 3000).astype(str),
                    "State": rng.choice(["CA", "NY", "TX"], 3000)})
rej.to_csv("tests/fixtures/rejected_sample.csv", index=False)
print("synthetic fixtures written")
