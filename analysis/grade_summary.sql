-- One row per grade for the Excel pricing model. Save the result as excel/grade_summary.csv.
select
  grade,
  count(*)                                         as loans,
  avg(int_rate)                                    as avg_apr,
  safe_divide(sum(is_default), sum(is_matured))    as default_rate,
  avg(lgd)                                         as avg_lgd,
  sum(funded_amnt)                                 as funded
from `{{project}}.lending_marts.fct_loans`
where is_matured = 1
group by grade
order by grade;
