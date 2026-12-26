-- Monthly funnel: applications, then issued loans, then defaults (defaults only count finished loans).
-- Approval rate = issued / (issued + rejected). The rejected file is every application Lending Club turned down.
with issued as (
  select date_trunc(date_key, month) as month, state_code,
         count(*) as issued, sum(is_matured) as matured, sum(is_default) as defaulted
  from `{{project}}.lending_marts.fct_loans`
  group by 1, 2
),
rejected as (
  select app_month as month, addr_state as state_code, sum(rejected_apps) as rejected
  from `{{project}}.lending_marts.stg_rejected_monthly`
  group by 1, 2
)
select
  coalesce(i.month, r.month)                                   as month,
  sum(coalesce(i.issued, 0) + coalesce(r.rejected, 0))         as applications,
  sum(coalesce(i.issued, 0))                                   as issued,
  safe_divide(sum(coalesce(i.issued, 0)),
              sum(coalesce(i.issued, 0) + coalesce(r.rejected, 0))) as approval_rate,
  safe_divide(sum(i.defaulted), sum(i.matured))                as default_rate_matured
from issued i
full outer join rejected r using (month, state_code)
group by 1
order by 1;
