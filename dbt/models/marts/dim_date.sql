select distinct
    issue_date                                  as date_key,
    extract(year from issue_date)               as year,
    extract(quarter from issue_date)            as quarter,
    date_trunc(issue_date, quarter)             as quarter_start
from {{ ref('stg_loans') }}
