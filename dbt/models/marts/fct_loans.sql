select
    l.loan_id,
    l.loan_id                                               as borrower_key,
    {{ surrogate_key(['l.term_months', 'l.purpose']) }} as product_key,
    l.addr_state                                            as state_code,
    l.issue_date                                            as date_key,
    l.issue_quarter,
    l.grade,
    l.sub_grade,
    l.funded_amnt,
    l.int_rate,
    l.installment,
    l.is_matured,
    l.is_default,
    case when l.is_default = 1
         then date_diff(coalesce(l.last_pymnt_date, l.issue_date), l.issue_date, month) end as months_to_default,
    case when l.is_default = 1
         then greatest(0, 1 - (l.total_rec_prncp + l.recoveries) / l.funded_amnt) end   as lgd
from {{ ref('stg_loans') }} l
