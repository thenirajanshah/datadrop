#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/.."
docker compose down --remove-orphans
rm -f terraform/terraform.tfstate*
docker compose up -d --wait floci
(cd terraform && terraform init -input=false && terraform apply -auto-approve)
docker compose up -d --build
echo "Ready: http://localhost:8000/docs"
