-- The data has no customer id, so each loan gets its own borrower row (what we knew at application).
select
    loan_id                                     as borrower_key,
    home_ownership,
    verification_status,
    emp_years,
    annual_inc,
    case when annual_inc < 40000 then '<40k'
         when annual_inc < 75000 then '40-75k'
         when annual_inc < 120000 then '75-120k'
         else '120k+' end                       as income_band,
    fico,
    case when fico < 660 then '<660'
         when fico < 700 then '660-699'
         when fico < 740 then '700-739'
         else '740+' end                        as fico_band,
    dti
from {{ ref('stg_loans') }}
