select app_month, addr_state, rejected_apps, avg_amount_requested
from {{ source('raw', 'rejected_monthly') }}
where app_month is not null
