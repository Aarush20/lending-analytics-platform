"""Sorts personal-loan complaints into six themes with an LLM, then checks it against my own labels.

The steps, in order:
    1. python ai/classify_complaints.py pull --project YOUR_PROJECT_ID --n 2000
    2. python ai/classify_complaints.py sample          # writes ai/labels_100.csv; then fill in `human_theme` yourself
    3. export ANTHROPIC_API_KEY=...; python ai/classify_complaints.py classify
    4. python ai/classify_complaints.py evaluate         # compares the model with the 100 I labelled
"""
import argparse
import json
import os

import pandas as pd

THEMES = ["payment_or_billing", "fees_or_interest", "credit_reporting", "collections_or_harassment",
          "loan_servicing_or_communication", "fraud_or_identity"]
RAW, OUT, LABELS = "data/complaints.parquet", "data/complaints_tagged.parquet", "ai/labels_100.csv"

QUERY = """
select complaint_id, date_received, product, sub_product, issue, consumer_complaint_narrative as narrative
from `bigquery-public-data.cfpb_complaints.complaint_database`
where product in ('Consumer Loan', 'Payday loan, title loan, or personal loan',
                  'Payday loan, title loan, personal loan, or advance loan')
  and consumer_complaint_narrative is not null
order by farm_fingerprint(cast(complaint_id as string))
limit {n}
"""

PROMPT = """Classify this consumer-loan complaint into exactly one theme:
{themes}
Reply with JSON only: {{"theme": "<one theme>"}}

Complaint:
{text}"""


def pull(project, n):
    from google.cloud import bigquery
    df = bigquery.Client(project=project).query(QUERY.format(n=n)).to_dataframe()
    df.to_parquet(RAW, index=False)
    print(f"{len(df):,} complaints -> {RAW}")


def sample():
    df = pd.read_parquet(RAW).sample(100, random_state=7)
    df[["complaint_id", "narrative"]].assign(human_theme="").to_csv(LABELS, index=False)
    print(f"Label the `human_theme` column in {LABELS} using: {', '.join(THEMES)}")


def classify(model):
    import anthropic
    client = anthropic.Anthropic()
    df = pd.read_parquet(RAW)
    themes = []
    for text in df.narrative:
        if not isinstance(text, str) or not text.strip():
            themes.append("no_narrative")          # empty complaint: nothing to classify, so don't call the model
            continue
        msg = client.messages.create(model=model, max_tokens=50,
                                     messages=[{"role": "user", "content": PROMPT.format(
                                         themes="\n".join(THEMES), text=text[:4000])}])
        try:
            t = json.loads(msg.content[0].text)["theme"]
        except (ValueError, KeyError):
            t = "unparsed"
        themes.append(t if t in THEMES else "unparsed")
    df.assign(llm_theme=themes).to_parquet(OUT, index=False)
    print(pd.Series(themes).value_counts())


def evaluate():
    lab = pd.read_csv(LABELS).dropna(subset=["human_theme"])
    tagged = pd.read_parquet(OUT)[["complaint_id", "llm_theme"]]
    m = lab.merge(tagged, on="complaint_id")
    print(f"accuracy on {len(m)} hand-labelled complaints: {(m.human_theme == m.llm_theme).mean():.1%}")
    print(pd.crosstab(m.human_theme, m.llm_theme))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["pull", "sample", "classify", "evaluate"])
    ap.add_argument("--project")
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--model", default=os.getenv("CLAUDE_MODEL", "claude-haiku-5-5"))
    a = ap.parse_args()
    {"pull": lambda: pull(a.project, a.n), "sample": sample,
     "classify": lambda: classify(a.model), "evaluate": evaluate}[a.step]()
