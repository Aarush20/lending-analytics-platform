# Lending Analytics Platform

I wanted one project that looks like the work a credit or pricing analyst actually does at a lender, so I built a
small version of a lender's data stack on public Lending Club data. Raw CSVs get cleaned with PySpark, loaded into
BigQuery and modelled in dbt. Everything else (the risk model, pricing, complaint analysis, the app) reads from
that one tested warehouse.

**Where it stands:** the code runs end to end on a small synthetic test file. I haven't done the full run on the
real data yet, so there are no results below. I'll add them, with the run date, once I have them.

## What I'm trying to find out
- How much do default rates move between vintages, grades and types of borrower?
- Can a simple PD model rank risk well on loans it hasn't seen? (AUC, Gini, KS and a decile check)
- Where should the approval cutoff sit if the goal is profit, and how many applicants does that turn away?
- Are some grades priced below what they cost once you count expected losses?
- What are people actually complaining about with personal loans?

## How it fits together
```text
Kaggle CSVs -> PySpark (ingest/) -> BigQuery lending_raw -> dbt staging -> star schema (lending_marts)
                                                                               |
CFPB complaints (BigQuery public data) -> ai/                                  +-> analysis/  funnel, vintages, PD model
                                                                               +-> excel/     pricing and FP&A
                                                                               +-> app/       cutoff simulator
```
The fact table `fct_loans` has one row per loan, with four dimensions around it (borrower, product, state, date).
I wrote down what each metric means and who owns it in [docs/governance.md](docs/governance.md), and the plan,
user stories and acceptance criteria are in [docs/PRD.md](docs/PRD.md).

## Results
Coming after the first full run.

## Running it yourself
You'll need the Kaggle dataset "Lending Club" by wordsforthewise. Download `accepted_2007_to_2018Q4.csv` and
`rejected_2007_to_2018Q4.csv` and unzip them into `data/`. They're too big for GitHub, so they aren't in the repo.

```bash
python -m venv .venv && source .venv/bin/activate     # on Windows: .venv\Scripts\activate
pip install -r requirements.txt                       # PySpark also needs Java 17
gcloud auth application-default login

# clean with PySpark, then load to BigQuery
python ingest/clean_loans.py --accepted data/accepted_2007_to_2018Q4.csv --rejected data/rejected_2007_to_2018Q4.csv
python ingest/load_bigquery.py --project YOUR_PROJECT_ID

# build and test the warehouse
cp dbt/profiles.example.yml ~/.dbt/profiles.yml       # put your project id in it
cd dbt && dbt build && dbt docs generate && cd ..

# PD model (the .sql files in analysis/ run in the BigQuery console; swap {{project}} for your project id)
python analysis/pd_model.py

# complaints
python ai/classify_complaints.py pull --project YOUR_PROJECT_ID
python ai/classify_complaints.py sample        # then label ai/labels_100.csv by hand
python ai/classify_complaints.py classify      # needs an ANTHROPIC_API_KEY
python ai/classify_complaints.py evaluate

# the app
streamlit run app/streamlit_app.py
```
The Excel model is built by hand; the steps are in [excel/README.md](excel/README.md).

If you just want to check the code runs, `python tests/make_fixture.py` writes a small fake dataset to
`tests/fixtures/`. It's made-up data for testing only and none of the results come from it.

## Shortcuts I took
- Lending Club gives a final status for each loan but not the month-by-month payments. So I use the last payment
  date as a rough default date, which makes the vintage curves approximate.
- For the PD model I only use 36-month loans issued up to 2015, because by the 2018 cut-off all of them have
  finished. I train on 2007 to 2013 and test on 2014 and 2015. I left out grade and interest rate since those
  are Lending Club's own risk score, and including them would just copy it.
- Profit is a rough one-period number: about 1.5 years of average life, a 5% funding cost, and loss given default
  taken from the training years by grade.
- Exposure at default is just the funded amount.
