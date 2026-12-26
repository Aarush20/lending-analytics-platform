-- Any row returned here is a bad loan: zero amount, a strange rate, or an issue date in the future.
select loan_id
from {{ ref('fct_loans') }}
where funded_amnt <= 0
   or int_rate not between 0 and 40
   or date_key > current_date()
