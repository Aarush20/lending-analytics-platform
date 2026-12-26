# The Excel pricing and FP&A model

This part I build by hand in Excel, because that's how pricing and finance teams actually work.

Start by running `analysis/grade_summary.sql` in BigQuery and saving the result as `excel/grade_summary.csv`.

## Pull the data in with Power Query
Data > Get Data > From Text/CSV, pick `grade_summary.csv`, click Transform Data, open the Advanced Editor and paste
in `power_query.m`. Close & Load it to a table called `grades`.

## Pricing sheet, one row per grade
- **Expected loss rate:** default rate × average LGD ÷ 1.5, so it's per year over a roughly 1.5-year life.
- **Funding cost, operating cost, target margin:** input cells (I started with 5%, 2% and 2%).
- **Break-even APR:** funding cost + operating cost + expected loss rate.
- **Required APR:** break-even plus the margin.
- **Gap in basis points:** (actual average APR − required APR) × 10,000. Negative means the grade is under-priced.

Then two what-if checks: a Data Table showing grade D's required APR for funding costs from 3 to 8% and operating
costs from 1 to 4%, and Goal Seek to find the funding cost where grade G only just breaks even.

## Why interest income changed (volume, rate, mix)
Pick two issue years. For each grade, the volume effect is the change in loan count × last year's average balance
× last year's rate. The rate effect is the change in rate × this year's balance. Whatever's left is mix. A
waterfall chart shows it best.
