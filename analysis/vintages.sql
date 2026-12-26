-- How fast each quarter's 36-month loans defaulted, as a running total by months on book.
-- Default timing is rough: it uses the last payment date.
with base as (
  select issue_quarter, months_to_default, is_default
  from `{{project}}.lending_marts.fct_loans` f
  join `{{project}}.lending_marts.dim_product` p using (product_key)
  where p.term_months = 36 and f.issue_quarter <= '2015-10-01'   -- fully matured by the data cut-off
),
sizes as (select issue_quarter, count(*) as loans from base group by 1),
mob as (select m from unnest(generate_array(0, 36, 3)) as m)
select
  s.issue_quarter,
  mob.m                                                         as months_on_book,
  s.loans,
  safe_divide(countif(b.is_default = 1 and b.months_to_default <= mob.m), s.loans) as cum_default_rate
from sizes s
cross join mob
join base b using (issue_quarter)
group by 1, 2, 3
order by 1, 2;
