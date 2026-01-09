Expenses API — Build & Deploy (Docker + Kubernetes)

Quick guide to build the Docker image, push to a registry, and deploy to Kubernetes.

1) Build the Docker image (local):

```bash
# from project root
docker build -t your-registry/expenses-api:latest .
```

2) Push to registry (Docker Hub / ECR / GCR):

```bash
# Example for Docker Hub (after docker login)
docker push your-registry/expenses-api:latest
```

3) Edit k8s manifest image:

Open `k8s/deployment.yaml` and replace `REPLACE_WITH_REGISTRY/expenses-api:latest` with your image name.

4) Apply manifests to your Kubernetes cluster:

```bash
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
```

5) Verify pods and service:

```bash
kubectl get pods -l app=expenses-api
kubectl get svc expenses-api
```

6) Port-forward to test locally:

```bash
kubectl port-forward svc/expenses-api 8080:80
# then in another shell:
curl -F "file=@expenses_template.xlsx" http://127.0.0.1:8080/analyze
```

Notes:
- Set SMTP and alert env vars in the k8s manifest under `spec.template.spec.containers[0].env` for production.
- Consider adding a HorizontalPodAutoscaler, liveness/readiness probes, and a proper Ingress for production traffic.
