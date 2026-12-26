# Product requirements: Lending Analytics Platform

## The problem
Picture a lender where the credit team, the pricing team and customer service all pull loan data their own way.
Each one ends up with a slightly different default rate, and nobody can agree on what "profit at this cutoff"
means. Decisions about who to approve and what to charge get made without a number everyone trusts.

## What I'm building
One tested warehouse of loans and applications that all the analysis reads from, and four things on top of it:
credit-risk analysis, a pricing model, complaint themes, and a small app for testing approval cutoffs.

## Who it's for
- **Credit risk analyst:** default rates by vintage and segment, a PD score, expected loss.
- **Pricing analyst:** the break-even rate for each grade, and which grades sit below it.
- **Head of lending:** the approval cutoff that makes the most money.
- **Customer experience lead:** what people complain about, and whether it's getting worse.

## How I'll know it works
- Every model in the warehouse passes its dbt tests on every run.
- Each metric has one definition (in `governance.md`), and the notebooks and app only read from the marts.
- The PD model is checked on loans from later years than it was trained on, with KS, Gini and a decile table.

## Not doing
Real-time scoring, collections, and monthly payment history (the data doesn't have it).

## Epics and stories
I scored priority with RICE: reach (people per quarter) × impact (1 to 3) × confidence (0 to 1), divided by effort
in days.

| Epic | Story | RICE |
| --- | --- | --- |
| Data foundation | As a credit analyst, I want clean loans in BigQuery so I'm not cleaning CSVs every time. | 4×3×1.0÷2 = 6.0 |
| Data foundation | As any analyst, I want a star schema with tested keys so joins never double-count loans. | 4×3×0.9÷3 = 3.6 |
| Credit risk | As a credit analyst, I want default curves by issue quarter so I can compare vintages. | 2×3×0.9÷1 = 5.4 |
| Credit risk | As head of lending, I want expected profit at each PD cutoff so I can pick one. | 1×3×0.8÷2 = 1.2 |
| Pricing | As a pricing analyst, I want the break-even rate per grade so I can spot under-priced grades. | 1×2×0.8÷1 = 1.6 |
| Complaints | As the CX lead, I want each complaint tagged with a theme so I can see what's rising. | 1×2×0.6÷2 = 0.6 |

### Acceptance criteria for three of them

Star schema:
```gherkin
Given the raw loans table has been loaded
When dbt build runs
Then fct_loans has exactly one row per loan_id
And every row joins to dim_borrower, dim_product, dim_geo and dim_date
And the run fails if any of these checks fail
```

Cutoff simulator:
```gherkin
Given loans scored with PD, LGD and exposure
When I move the PD cutoff slider
Then approval rate, expected loss and profit update for the loans under the cutoff
And I can see which cutoff gives the most profit
```

Complaint themes, the awkward case:
```gherkin
Given a complaint with no narrative text
When the classifier runs
Then it's tagged "no_narrative" and never sent to the model
```

## Done means
The code is committed, dbt tests pass, and any number in the README comes from the latest run, with its date.
