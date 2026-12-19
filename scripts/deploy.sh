#!/usr/bin/env bash
set -euo pipefail

docker compose pull prometheus grafana jaeger
minikube -p devops-project image build -t moeness2003/devops-project-api:latest .
minikube -p devops-project image load prom/prometheus:v2.55.1 grafana/grafana:11.3.1 jaegertracing/all-in-one:1.60.0
kubectl --context=devops-project apply -f k8s/00-namespace.yaml
kubectl --context=devops-project apply -f k8s/
kubectl --context=devops-project rollout restart deployment/devops-project-api -n devops-project
kubectl --context=devops-project rollout status deployment/devops-project-api -n devops-project --timeout=180s

printf '%s\n' "API deployed. Run: kubectl port-forward -n devops-project svc/devops-project-api 8000:8000"
