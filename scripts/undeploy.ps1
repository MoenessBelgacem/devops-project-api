$ErrorActionPreference = "Stop"
kubectl --context=devops-project delete namespace devops-project --ignore-not-found=true
