"""boto3 helpers for the AWS path.

None of this has been run against a real account. boto3 is imported inside the
functions so the local pipeline works without it installed.
"""

from __future__ import annotations

from pathlib import Path


def upload(bucket: str, key: str, path: Path) -> str:
    """Upload one file to S3 and return its URI."""
    import boto3

    boto3.client("s3").upload_file(str(path), bucket, key)
    return f"s3://{bucket}/{key}"


def list_keys(bucket: str, prefix: str) -> list[str]:
    import boto3

    response = boto3.client("s3").list_objects_v2(Bucket=bucket, Prefix=prefix)
    return [item["Key"] for item in response.get("Contents", [])]


def run_athena_query(database: str, sql: str, output: str,
                     poll_seconds: float = 1.0) -> str:
    """Start an Athena query, wait for it, and return the result location."""
    import time

    import boto3

    client = boto3.client("athena")
    started = client.start_query_execution(
        QueryString=sql,
        QueryExecutionContext={"Database": database},
        ResultConfiguration={"OutputLocation": output},
    )
    execution_id = started["QueryExecutionId"]
    while True:
        status = client.get_query_execution(QueryExecutionId=execution_id)
        state = status["QueryExecution"]["Status"]["State"]
        if state in {"SUCCEEDED", "FAILED", "CANCELLED"}:
            return state
        time.sleep(poll_seconds)
