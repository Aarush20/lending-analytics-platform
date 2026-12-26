# Definitions, data checks and risk indicators

Half the arguments in analytics are really about two people using the same word differently, so I wrote the
definitions down once and pointed everything at them.

## Glossary
| Term | What it means here | Owner | Where it lives |
| --- | --- | --- | --- |
| Loan | One issued Lending Club loan, identified by `loan_id` | Credit risk | `fct_loans` |
| Issue month | The month the loan was funded | Credit risk | `dim_date` |
| Vintage | All loans issued in the same quarter | Credit risk | `fct_loans.issue_quarter` |
| Matured loan | A loan that has finished: fully paid, or charged off / defaulted | Credit risk | `fct_loans.is_matured` |
| Default | Final status of Charged Off or Default | Credit risk | `fct_loans.is_default` |
| Default rate | Defaults divided by matured loans (not all loans, or young vintages look safer than they are) | Credit risk | marts |
| Months to default | Months from issue to the last payment, for loans that defaulted. Approximate. | Credit risk | `fct_loans.months_to_default` |
| PD | The model's probability that a new loan defaults | Credit risk | `analysis/pd_model.py` |
| LGD | For a defaulted loan, 1 minus (principal repaid + recoveries) divided by the funded amount | Credit risk | `fct_loans.lgd` |
| EAD | The funded amount at issue (a simplification) | Credit risk | `fct_loans.funded_amnt` |
| Expected loss | PD × LGD × EAD | Credit risk | analysis |
| APR | The interest rate charged | Pricing | `fct_loans.int_rate` |
| Break-even APR | Funding cost + operating cost + expected loss rate | Pricing | `excel/` |
| Approval rate | Issued loans divided by issued plus rejected applications, for a month and state | Credit policy | `analysis/funnel.sql` |
| Complaint theme | One of six themes the classifier assigns | CX | `ai/` |

## Data checks (these run as dbt tests)
1. `loan_id` is unique and never empty in `fct_loans`.
2. The funded amount is above zero.
3. The interest rate is between 0 and 40%.
4. Grade is A to G.
5. The issue date is filled in and isn't in the future.
6. Every row in the fact table has a match in each dimension.

## Risk indicators to watch
| Indicator | How it's measured | Amber | Red |
| --- | --- | --- | --- |
| Vintage default rate | Latest finished vintage against the average of the four before it | 10% higher | 25% higher |
| Approval rate | Issued divided by applications, each month | 5 points down on last quarter | 10 points down |
| Grade G share | Share of new loans that are grade G | 3% | 5% |
| Complaint rate | Complaints per 1,000 new loans (rough: the two sources cover different people) | 20% up on last quarter | 50% up |
| Data freshness | Days since dbt last built successfully | 7 | 14 |

These thresholds are a starting point for a conversation, not limits I've calibrated.
