select distinct addr_state as state_code
from {{ ref('stg_loans') }}
where addr_state is not null
