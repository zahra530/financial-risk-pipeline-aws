# Loan portfolio risk pipeline

A small, honest data pipeline: land the raw file, validate the schema, build a curated table, then query it for the numbers a risk team actually looks at, which here are default rate by credit-limit band and expected loss on the portfolio.

The code is written so the same pipeline runs in two places: on AWS (S3 for landing and curated, Glue for the transform, Athena for the SQL) and locally with directories and SQLite. **Only the local path has been run.** The AWS path is written but not executed, because it needs an AWS account; the README says exactly which is which.

## The data

[Default of Credit Card Clients](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients), the public dataset from the UCI Machine Learning Repository: 30,000 credit-card clients in Taiwan, with credit limit, bill and payment history, and whether they defaulted the following month. Default rate in the data is 22.12%.

The raw file is not in this repository. Put the CSV at `data/raw/credit_default.csv`; the UCI page carries the citation and terms.

**This is a public dataset used for this project, not the data from the original coursework project, which is not published.** Every number below belongs to this dataset.

## What it does

1. **Land** (`src/ingest.py`): copy the raw file, untouched, into the landing area. On AWS this is an upload to `s3://<bucket>/landing/credit_default/`. Keeping the raw bytes means every later table can be rebuilt from source.
2. **Validate** (`src/transform.py`): the stage that stops a bad load. It fails loudly on missing columns, a default flag that is not 0/1, a non-positive credit limit, or ages outside 18 to 100. Negative bill amounts are allowed on purpose: that is a credit balance, not an error.
3. **Curate** (`src/transform.py`): rename the target column, drop the row id, and add exposure (the most recent bill, floored at zero) and credit utilisation.
4. **Load** (`run_pipeline.py`): the curated table goes into SQLite locally, or into the Glue catalogue as an Athena table on AWS.
5. **Query** (`sql/default_rate_by_band.sql`): plain SQL, the same text in both places.

## Results on the full dataset

Run locally on all 30,000 clients:

| Credit limit | Default rate | Clients |
| --- | --- | --- |
| under 50k | 36.07% | 4,311 |
| 50k to 150k | 25.20% | 10,979 |
| 150k to 300k | 16.82% | 9,593 |
| over 300k | 13.68% | 5,117 |

Portfolio totals: exposure 1.54bn, expected loss 144.9m at an assumed 45% loss given default.

Two things this does not do, stated plainly:
- **No portfolio VaR.** The code reports the 99th percentile of a single client's loss (91,336), which is not the same thing. A portfolio VaR needs a distribution over how many clients default together, usually by simulation over default probabilities and correlations. Labelling a quantile of one client's loss "VaR" would be wrong, so it is not labelled that way.
- **Loss given default is an assumption**, 45%, not a number measured from this data, which has no recovery information. Expected loss moves directly with it.

## Run it

```bash
pip install -r requirements.txt
python3 run_pipeline.py          # prints the table and the portfolio totals
python3 -m unittest discover -s tests
```

## The AWS path

Written, not run. On AWS the same three stages are:

| Local | AWS |
| --- | --- |
| `data/landing/` | `s3://<bucket>/landing/credit_default/` |
| `src/transform.py` on pandas | the same code as a Glue Python shell job |
| SQLite table | Glue catalogue table queried by Athena, DDL in `aws/athena_ddl.sql` |
| `data/curated/` | `s3://<bucket>/curated/credit_default/` |

`src/aws_io.py` holds the boto3 calls (upload, list, and an Athena query runner). boto3 is imported only inside the functions, so the local path runs without it. Nothing in this repository has been executed against a real bucket, and the README of any deployment should say so.

## What I would do next

- Replace the assumed LGD with a measured one, and model defaults by segment rather than one portfolio-wide rate.
- Add a proper portfolio VaR by simulating default counts per segment.
- Add a data-quality report per run (row counts in, rows out, rejected rows and why) rather than failing on the first bad row.
- Move the transform to a partitioned table by month if the source grows.

## What is in here

| Path | What it does |
| --- | --- |
| `src/ingest.py` | landing stage |
| `src/transform.py` | validation and curation |
| `src/config.py` | local paths and the AWS names they stand in for |
| `src/aws_io.py` | boto3 upload and Athena query helpers (not run here) |
| `run_pipeline.py` | the local end-to-end run |
| `sql/default_rate_by_band.sql` | the risk query |
| `aws/athena_ddl.sql` | the Athena table over the curated prefix |
| `tests/` | unit tests for validation, curation and the query |
