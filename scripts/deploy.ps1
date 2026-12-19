$ErrorActionPreference = "Stop"

$minikubeCommand = (Get-Command minikube -ErrorAction SilentlyContinue).Source
if (-not $minikubeCommand) {
    $minikubeCommand = "C:\Program Files\Kubernetes\Minikube\minikube.exe"
}
if (-not (Test-Path -LiteralPath $minikubeCommand)) {
    throw "Minikube is not installed or not available in PATH."
}

Write-Host "Building the API image inside Minikube..."
docker compose pull prometheus grafana jaeger
if ($LASTEXITCODE -ne 0) { throw "Observability images could not be pulled." }

& $minikubeCommand -p devops-project image build -t moeness2003/devops-project-api:latest .
if ($LASTEXITCODE -ne 0) { throw "Minikube image build failed." }
& $minikubeCommand -p devops-project image load prom/prometheus:v2.55.1 grafana/grafana:11.3.1 jaegertracing/all-in-one:1.60.0
if ($LASTEXITCODE -ne 0) { throw "Observability images could not be loaded into Minikube." }

kubectl --context=devops-project apply -f .\k8s\00-namespace.yaml
if ($LASTEXITCODE -ne 0) { throw "Kubernetes namespace could not be created." }
kubectl --context=devops-project apply -f .\k8s\
if ($LASTEXITCODE -ne 0) { throw "Kubernetes manifests could not be applied." }

kubectl --context=devops-project rollout restart deployment/devops-project-api -n devops-project
if ($LASTEXITCODE -ne 0) { throw "API deployment could not be restarted." }
kubectl --context=devops-project rollout status deployment/devops-project-api -n devops-project --timeout=180s
if ($LASTEXITCODE -ne 0) { throw "API deployment did not become ready." }

Write-Host "API deployed. Run: kubectl port-forward -n devops-project svc/devops-project-api 8000:8000"
