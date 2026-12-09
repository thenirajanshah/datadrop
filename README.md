![CI](https://github.com/thenirajanshah/datadrop/actions/workflows/ci.yml/badge.svg)

# DataDrop

A CSV ingestion and analytics pipeline that runs on a local AWS emulator ([Floci](https://floci.io)), provisioned with Terraform and tested and published through GitHub Actions. No AWS account or cost needed.

## What it does
Upload a CSV to the API. It is stored in S3, a job is queued in SQS, and a worker analyzes it with Pandas (row count, nulls, column stats). The result is saved in DynamoDB and returned by the API.

## Architecture
```mermaid
flowchart LR
    C[Client] -->|POST /upload| A[FastAPI]
    A -->|raw CSV| S3[(S3)]
    A -->|job message| Q[[SQS]]
    A -->|status PENDING| D[(DynamoDB)]
    Q --> W[Worker + Pandas]
    W -->|read CSV| S3
    W -->|result DONE| D
    C -->|GET /jobs/id| A
    A --> D
```

## Tech stack
| Area | Tools |
|---|---|
| App | Python, FastAPI, Pandas, boto3 |
| Local AWS | Floci (S3, SQS, DynamoDB) |
| Containers | Docker, Docker Compose |
| IaC | Terraform |
| CI/CD | GitHub Actions, GHCR |
| Quality | pytest, Ruff |

## Run it locally
```bash
docker compose up -d floci
cd terraform && terraform init && terraform apply -auto-approve && cd ..
docker compose up -d --build

curl -F "file=@sample.csv" http://localhost:8000/upload
curl http://localhost:8000/jobs/<job_id>
```
Interactive docs: http://localhost:8000/docs

## Run the tests
```bash
pip install pytest httpx
pytest tests/ -v
```

## CI/CD pipeline
On every push: Ruff lint, Terraform format check, start Floci, `terraform apply`, start the app, run integration tests. On `main`, if tests pass, the API and worker images are published to GitHub Container Registry.

## What I learned
- Running AWS services locally and pointing boto3 and Terraform at them
- Multi-container apps with Docker Compose
- Provisioning infrastructure with Terraform
- Integration testing in CI with real services
- Building and publishing images with GitHub Actions