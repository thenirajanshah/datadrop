import json
import os
import uuid

import boto3
from fastapi import FastAPI, File, HTTPException, UploadFile

BUCKET = os.getenv("BUCKET_NAME", "datadrop-raw")
QUEUE = os.getenv("QUEUE_NAME", "datadrop-jobs")
TABLE = os.getenv("TABLE_NAME", "datadrop-results")

# boto3 reads AWS_ENDPOINT_URL from the environment, so these talk to Floci
s3 = boto3.client("s3")
sqs = boto3.client("sqs")
table = boto3.resource("dynamodb").Table(TABLE)
queue_url = sqs.get_queue_url(QueueName=QUEUE)["QueueUrl"]

app = FastAPI(title="DataDrop")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are allowed")
    job_id = str(uuid.uuid4())
    key = f"raw/{job_id}.csv"
    s3.put_object(Bucket=BUCKET, Key=key, Body=await file.read())
    table.put_item(Item={"job_id": job_id, "status": "PENDING", "filename": file.filename})
    sqs.send_message(QueueUrl=queue_url, MessageBody=json.dumps({"job_id": job_id, "key": key}))
    return {"job_id": job_id, "status": "PENDING"}


@app.get("/jobs/{job_id}")
def get_job(job_id: str):
    item = table.get_item(Key={"job_id": job_id}).get("Item")
    if not item:
        raise HTTPException(status_code=404, detail="Job not found")
    if "result" in item:
        item["result"] = json.loads(item["result"])
    return item