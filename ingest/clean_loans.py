"""Cleans the two Lending Club files with PySpark and saves them as Parquet.

Usage:
    python ingest/clean_loans.py --accepted data/accepted_2007_to_2018Q4.csv \
        --rejected data/rejected_2007_to_2018Q4.csv --out data/clean
"""
import argparse

from pyspark.sql import SparkSession, functions as F

KEEP = ["id", "loan_amnt", "funded_amnt", "term", "int_rate", "installment", "grade", "sub_grade",
        "emp_length", "home_ownership", "annual_inc", "verification_status", "issue_d", "loan_status",
        "purpose", "addr_state", "dti", "delinq_2yrs", "fico_range_low", "fico_range_high",
        "inq_last_6mths", "open_acc", "pub_rec", "revol_bal", "revol_util", "total_acc",
        "total_rec_prncp", "recoveries", "last_pymnt_d", "application_type"]
DEFAULT = ["Charged Off", "Default", "Does not meet the credit policy. Status:Charged Off"]
PAID = ["Fully Paid", "Does not meet the credit policy. Status:Fully Paid"]


def month(col):
    return F.to_date(F.col(col), "MMM-yyyy")


def clean_accepted(df):
    df = (df.select(*KEEP)
          .withColumn("loan_id", F.col("id").cast("long"))
          .filter(F.col("loan_id").isNotNull())            # the CSV has a couple of summary lines at the bottom; this drops them
          .withColumn("term_months", F.regexp_extract("term", r"(\d+)", 1).cast("int"))
          .withColumn("int_rate", F.regexp_replace(F.col("int_rate").cast("string"), "%", "").cast("double"))
          .withColumn("revol_util", F.regexp_replace(F.col("revol_util").cast("string"), "%", "").cast("double"))
          .withColumn("emp_years", F.when(F.col("emp_length").startswith("<"), 0)
                      .otherwise(F.regexp_extract("emp_length", r"(\d+)", 1).cast("int")))
          .withColumn("issue_date", month("issue_d"))
          .withColumn("last_pymnt_date", month("last_pymnt_d"))
          .withColumn("is_default", F.col("loan_status").isin(DEFAULT).cast("int"))
          .withColumn("is_matured", F.col("loan_status").isin(DEFAULT + PAID).cast("int")))
    for c in ["loan_amnt", "funded_amnt", "installment", "annual_inc", "dti", "delinq_2yrs", "fico_range_low",
              "fico_range_high", "inq_last_6mths", "open_acc", "pub_rec", "revol_bal", "total_acc",
              "total_rec_prncp", "recoveries"]:
        df = df.withColumn(c, F.col(c).cast("double"))
    return df.drop("id", "term", "issue_d", "last_pymnt_d", "emp_length").dropDuplicates(["loan_id"])


def rollup_rejected(df):
    """The rejected file is huge, so I only keep monthly counts per state."""
    return (df.withColumn("app_month", F.trunc(F.to_date("Application Date"), "month"))
            .withColumn("amount", F.col("Amount Requested").cast("double"))
            .groupBy("app_month", F.col("State").alias("addr_state"))
            .agg(F.count("*").alias("rejected_apps"), F.avg("amount").alias("avg_amount_requested")))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--accepted", required=True)
    p.add_argument("--rejected")
    p.add_argument("--out", default="data/clean")
    a = p.parse_args()

    spark = SparkSession.builder.appName("lending-clean").config("spark.driver.memory", "4g").getOrCreate()
    read = lambda path: spark.read.csv(path, header=True, inferSchema=False, multiLine=True, escape='"')

    raw = read(a.accepted)
    loans = clean_accepted(raw)
    loans.write.mode("overwrite").parquet(f"{a.out}/loans")
    print(f"accepted: {raw.count():,} raw rows -> {loans.count():,} clean loans")

    if a.rejected:
        rej = rollup_rejected(read(a.rejected))
        rej.write.mode("overwrite").parquet(f"{a.out}/rejected_monthly")
        print(f"rejected: {rej.count():,} month-state rows")
    spark.stop()


if __name__ == "__main__":
    main()
