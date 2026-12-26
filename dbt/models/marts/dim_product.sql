select
    {{ surrogate_key(['term_months', 'purpose']) }} as product_key,
    term_months,
    purpose
from {{ ref('stg_loans') }}
group by term_months, purpose
