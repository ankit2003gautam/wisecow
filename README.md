# Wisecow on Kubernetes

Containerised and deployed [Wisecow](https://github.com/nyrahul/wisecow) (a small bash web server that returns a random quote said by a cow) on Kubernetes, with TLS and an automated CI/CD pipeline.

## Architecture

    git push -> GitHub Actions: build image -> push to GHCR -> self-hosted runner: kubectl apply

    browser --HTTPS--> Traefik (Ingress, TLS ends here) --HTTP--> Service --> 2 Wisecow pods

| Part | Tool |
|---|---|
| Container image | Docker (Debian slim, `tini` as PID 1, non-root user) |
| Cluster | k3d (k3s inside Docker) |
| Ingress | Traefik (ships with k3s) |
| TLS certificate | cert-manager, self-signed Issuer |
| Registry | GitHub Container Registry (ghcr.io) |
| CI/CD | GitHub Actions |

## Repository layout

| File | Purpose |
|---|---|
| `wisecow.sh` | The original application |
| `Dockerfile` | Builds the image |
| `k8s/deployment.yaml` | 2 replicas of the app, container port 4499 |
| `k8s/service.yaml` | Stable address for the pods (port 80 -> 4499) |
| `k8s/certificate.yaml` | cert-manager Issuer and Certificate for `wisecow.localhost` |
| `k8s/ingress.yaml` | HTTPS entry point through Traefik |
| `.github/workflows/ci-cd.yaml` | Build, push and deploy pipeline |

## Dockerfile decisions

- `--no-install-recommends` keeps the image small by skipping optional packages.
- `ENV PATH` adds `/usr/games`, where Debian installs `fortune` and `cowsay`.
- `netcat-openbsd` is required because the script uses `nc -lN`.
- `tini` runs as PID 1 so `SIGTERM` reaches the script. Without it, `docker stop` waited about 10 seconds and then force-killed the container. With it, the container stops in under a second.
- `WORKDIR /tmp` and `USER 10001`: the script creates a FIFO file in its working directory, and the container runs as a non-root user, so the working directory must be writable.

## Run it locally

Requirements: Docker, `kubectl`, `k3d`.

1. Build the image:

        docker build -t wisecow:local .

2. Create a cluster (port 443 is mapped for HTTPS) and load the image:

        k3d cluster create wisecow -p "443:443@loadbalancer"
        k3d image import wisecow:local -c wisecow

3. Install cert-manager:

        kubectl apply -f https://github.com/cert-manager/cert-manager/releases/latest/download/cert-manager.yaml
        kubectl wait --for=condition=Available deployment --all -n cert-manager --timeout=180s

4. Deploy the app, certificate and ingress:

        kubectl apply -f k8s/
        kubectl get pods,svc,ingress,certificate

5. Test over HTTPS (`-k` because the certificate is self-signed):

        curl -vk --resolve wisecow.localhost:443:127.0.0.1 https://wisecow.localhost

## TLS

cert-manager creates a self-signed certificate for `wisecow.localhost` and stores it in the `wisecow-tls` Secret. The Ingress references that Secret, so Traefik terminates TLS 1.3 and forwards plain HTTP to the Service inside the cluster. Browsers show a warning because the certificate is not signed by a trusted CA. For a real domain, the Issuer would be replaced with Let's Encrypt.

## CI/CD

Workflow: `.github/workflows/ci-cd.yaml`, triggered on every push to `main`.

1. **build** (GitHub-hosted runner): builds the image and pushes it to `ghcr.io/<owner>/wisecow:<commit SHA>`. Tagging with the commit SHA means every image maps to exactly one commit.
2. **deploy** (self-hosted runner): replaces the image name in `k8s/deployment.yaml`, runs `kubectl apply -f k8s/` and waits for `kubectl rollout status`. It only runs if `build` succeeded.

A self-hosted runner is used because GitHub-hosted runners cannot reach a cluster running on a local machine. Because the repository is public, fork pull request workflows require approval, and the workflow has no `pull_request` trigger.

## Limitations and next steps

- Wisecow serves one request at a time (`nc` handles a single connection), so replicas help, but under load a proper web server would be needed.
- The certificate is self-signed. Production would use a real domain with Let's Encrypt.
- No readiness or liveness probes, resource limits or image scanning yet.
- The deploy job depends on a runner running on a personal machine.

## Credits

Application source: [nyrahul/wisecow](https://github.com/nyrahul/wisecow).

## Problem Statement 2: scripts

Two objectives, both in Python (`scripts/`):

- `app_health_check.py`: checks an application URL and prints UP when it returns a 2xx status. A 4xx/5xx status, a timeout or a refused connection count as DOWN. Exit code is 0 when up and 1 when down.
  Usage: `python3 scripts/app_health_check.py https://wisecow.localhost`
- `system_health.py`: checks CPU, memory, disk usage and process count against thresholds set at the top of the file, prints a report, and appends alerts to `system_health.log`. Exit code is 1 if any alert fired.
  Usage: `python3 scripts/system_health.py`
