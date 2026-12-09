import io
import json
import os

import boto3
import pandas as pd

BUCKET = os.getenv("BUCKET_NAME", "datadrop-raw")
QUEUE = os.getenv("QUEUE_NAME", "datadrop-jobs")
TABLE = os.getenv("TABLE_NAME", "datadrop-results")

s3 = boto3.client("s3")
sqs = boto3.client("sqs")
table = boto3.resource("dynamodb").Table(TABLE)
queue_url = sqs.get_queue_url(QueueName=QUEUE)["QueueUrl"]


def analyze(raw: bytes) -> dict:
    df = pd.read_csv(io.BytesIO(raw))
    return {
        "rows": int(len(df)),
        "columns": list(df.columns),
        "nulls": {col: int(n) for col, n in df.isnull().sum().items()},
        "numeric": json.loads(df.describe().to_json()),
    }


def set_status(job_id, status, **extra):
    names = {"#s": "status"}
    values = {":s": status}
    expr = "SET #s = :s"
    for i, (k, v) in enumerate(extra.items()):
        names[f"#k{i}"] = k
        values[f":v{i}"] = v
        expr += f", #k{i} = :v{i}"
    table.update_item(
        Key={"job_id": job_id},
        UpdateExpression=expr,
        ExpressionAttributeNames=names,
        ExpressionAttributeValues=values,
    )


def process(message):
    body = json.loads(message["Body"])
    job_id, key = body["job_id"], body["key"]
    try:
        raw = s3.get_object(Bucket=BUCKET, Key=key)["Body"].read()
        set_status(job_id, "DONE", result=json.dumps(analyze(raw)))
        print(f"Job {job_id} done")
    except Exception as e:  # noqa: BLE001
        set_status(job_id, "FAILED", error=str(e))
        print(f"Job {job_id} failed: {e}")


def main():
    print("Worker started, waiting for jobs...")
    while True:
        resp = sqs.receive_message(QueueUrl=queue_url, MaxNumberOfMessages=5, WaitTimeSeconds=5)
        for msg in resp.get("Messages", []):
            process(msg)
            sqs.delete_message(QueueUrl=queue_url, ReceiptHandle=msg["ReceiptHandle"])


if __name__ == "__main__":
    main()