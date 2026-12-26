"""Loads the cleaned Parquet into BigQuery (dataset `lending_raw`). Re-running it just replaces the tables.

Usage:
    gcloud auth application-default login
    python ingest/load_bigquery.py --project YOUR_PROJECT_ID --src data/clean
"""
import argparse
import glob

from google.cloud import bigquery


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--project", required=True)
    p.add_argument("--src", default="data/clean")
    p.add_argument("--dataset", default="lending_raw")
    a = p.parse_args()

    client = bigquery.Client(project=a.project)
    ds = bigquery.Dataset(f"{a.project}.{a.dataset}")
    ds.location = "US"
    client.create_dataset(ds, exists_ok=True)

    cfg = bigquery.LoadJobConfig(source_format=bigquery.SourceFormat.PARQUET,
                                 write_disposition="WRITE_TRUNCATE")
    for table in ["loans", "rejected_monthly"]:
        files = glob.glob(f"{a.src}/{table}/*.parquet")
        if not files:
            print(f"{table}: no files, skipped")
            continue
        dest = f"{a.project}.{a.dataset}.{table}"
        for i, f in enumerate(files):
            cfg.write_disposition = "WRITE_TRUNCATE" if i == 0 else "WRITE_APPEND"
            with open(f, "rb") as fh:
                client.load_table_from_file(fh, dest, job_config=cfg).result()
        print(f"{table}: {client.get_table(dest).num_rows:,} rows in {dest}")


if __name__ == "__main__":
    main()
