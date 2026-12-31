# secure-ml-api

An SMS spam classifier API, used as a small MLSecOps lab: safe model loading, a hardened container, CI security gates, Kubernetes isolation, monitoring, runtime detection and adversarial testing.

It is a learning project that runs locally. It is not a production service.

## Architecture

```mermaid
flowchart LR
  pr["Pull request"] --> ci["GitHub Actions: tests and security gates"] --> main["main branch"]
  data["UCI dataset (checksum)"] --> build["docker build: trains the model"]
  main -. "manual deploy" .-> build
  subgraph mk["Minikube"]
    client["Labelled client"] -- "allowed by NetworkPolicy" --> api["API pod: non-root, read-only"]
    prom["Prometheus"] -- "scrapes /metrics" --> api
    graf["Grafana"] --> prom
    falco["Falco"] -. "watches system calls" .-> api
  end
  build --> api
```

CI tests and scans the code. It does not deploy.

## Quick start

Needs Linux or WSL2, [uv](https://docs.astral.sh/uv/) and Docker with Buildx.

```bash
bash scripts/fetch_data.sh
uv sync --locked
uv run pytest -q
uv run python -m app.train
MODEL_SHA256=$(cat models/model.sha256) uv run uvicorn app.main:app --port 8000
```

```bash
curl -s localhost:8000/predict -H 'content-type: application/json' \
  -d '{"text":"WINNER! Claim your free prize, call now"}'
```

Stop the server before the next steps.

### Container and scans

```bash
bash scripts/verify_container.sh   # build and check the hardened image
bash scripts/scan_selftest.sh      # each scanner must catch a planted problem
bash scripts/scan.sh               # the gates CI runs
```

### Kubernetes, monitoring and runtime detection

Needs Minikube 1.39.0 and Helm 4.3.3.

```bash
minikube start --driver=docker --kubernetes-version=v1.37.0 --cni=calico --cpus=4 --memory=6g
bash scripts/kube_up.sh
bash scripts/kube_netpol_test.sh
bash scripts/monitor_up.sh
bash scripts/traffic.sh

helm repo add falcosecurity https://falcosecurity.github.io/charts
helm upgrade --install falco falcosecurity/falco --version 9.2.2 \
  -n falco --create-namespace -f falco/values.yaml --wait
```

Grafana (user `admin`):

```bash
minikube kubectl -- get secret grafana -n monitoring -o jsonpath='{.data.password}' | base64 -d; echo
minikube kubectl -- port-forward -n monitoring svc/grafana 3000:3000
```

### Adversarial lab (NVIDIA GPU)

```bash
uv run --project adversarial python -m adversarial.lab
```

## Results

| Area | Result | Evidence |
|---|---|---|
| Tests | 11 pass | [tests.txt](docs/evidence/tests.txt) |
| Model, held-out set | precision 0.90, recall 0.95, F1 0.92 | [tests.txt](docs/evidence/tests.txt), [container.txt](docs/evidence/container.txt) |
| Container | non-root, read-only, no capabilities | [container.txt](docs/evidence/container.txt) |
| Scanners | each catches a planted problem | [scan-selftest.txt](docs/evidence/scan-selftest.txt) |
| Image scan | no fixable HIGH/CRITICAL; 53 unfixed HIGH in the Debian base when captured | [trivy-image-full.txt](docs/evidence/trivy-image-full.txt) |
| Network policy | unlabelled client and outbound traffic blocked | [kubernetes.txt](docs/evidence/kubernetes.txt) |
| Latency | p95 about 2 ms inside the app, under light test traffic | [grafana.png](docs/evidence/grafana.png) |
| Runtime detection | alert on a shell in the API pod | [falco-alert.txt](docs/evidence/falco-alert.txt) |

### CI blocks unsafe code

![A pull request blocked by a failed scan](docs/evidence/ci-blocked.png)

### Dashboard

![Grafana dashboard](docs/evidence/grafana.png)

### Adversarial testing

Spam that gets through, out of 128 test messages (missed unaltered, plus caught spam that evaded after alteration). Lower is better.

| Model | Unaltered | Lookalike letters | Typos | Spacing |
|---|---|---|---|---|
| TF-IDF + logistic regression (served) | 7 | 36 | 20 | 20 |
| Same, retrained on altered text | 7 | 17 | 10 | 17 |
| DistilBERT | 3 | 34 | 8 | 34 |
| DistilBERT, retrained | 14 | 16 | 16 | 21 |

Retraining the TF-IDF model made it much harder to fool without missing more unaltered spam. DistilBERT's low attack success after retraining came partly at the cost of missing more spam. Evidence: [summary](docs/evidence/adversarial-summary.txt), [full results](docs/evidence/adversarial.json).

One epoch of DistilBERT on the clean data (batch size 32, float32): 180.7 s on a Ryzen 7 7700X, 11.5 s on an RTX 5060 ([CPU log](docs/evidence/adversarial-cpu.txt), [GPU log](docs/evidence/adversarial.txt)). Peak GPU memory used by PyTorch in training: 2078 MiB allocated, 2630 MiB reserved.

Both retrained models are saved in `models/adversarial/`, which is not in Git. [Their checksums](docs/evidence/adversarial-models.sha256) identify the exact files.

Limits: one random seed (a repeat run gave the same scores); fixed attacks that do not adapt to the model; retraining used the same attack types as the test.

## Threat model

| Threat | Control | What is still open |
|---|---|---|
| Malicious model file | skops with an explicit type allowlist, SHA-256 check | The expected hash is read from the same image |
| Oversized or malformed input | 16 KiB body limit, strict schema | No authentication or rate limit |
| Leaked secret, unsafe code, vulnerable dependency | gitleaks, Semgrep, Trivy as required checks | Rules change over time; unfixed image CVEs do not fail the build |
| Changed upstream image or action | Digests and commit SHAs for base images, scanners and actions | Falco and Kubernetes components are pinned by version only |
| Compromised app process | Non-root, read-only filesystem, no capabilities, seccomp | Code could still run in memory |
| Movement or data theft from the pod | Default-deny NetworkPolicy | The monitoring namespace has no policy |
| Shell opened in the pod | Falco alert | Detects only; alerts are not sent anywhere |
| Spam altered to evade the model | Measured in the adversarial lab | The served model is not the retrained one; `/metrics` is open to allowed clients |

## Two-minute demo

| Time | Show | Say |
|---|---|---|
| 0:00 | Diagram | A small model, secured from commit to runtime |
| 0:20 | Blocked pull request screenshot | Unsafe code cannot be merged |
| 0:40 | `bash scripts/kube_netpol_test.sh` | The same request works without the policy and fails with it |
| 1:10 | `minikube kubectl -- exec -it -n secure-ml deploy/api -- sh`, then the Falco log | A shell in the pod raises an alert with the pod name |
| 1:30 | Grafana | Traffic, errors and what the model predicts |
| 1:45 | Adversarial table | Attacks, the fix, and the trade-off it exposed |

Falco log:

```bash
minikube kubectl -- logs -n falco daemonset/falco -c falco | grep -i 'shell was spawned'
```
