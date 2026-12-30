# Progress

## Done
- README: architecture, threat model, results and demo script
- Adversarial testing: attacks on both models, before and after retraining (docs/evidence/adversarial-summary.txt)
- Runtime detection: Falco alerts on a shell inside the pod (docs/evidence/falco-alert.txt)
- Monitoring: latency, errors and predictions in Grafana (docs/evidence/grafana.png)
- Kubernetes: restricted pod, NetworkPolicy shown blocking traffic (docs/evidence/kubernetes.txt)
- CI gates: an unsafe commit was blocked (docs/evidence/ci-blocked.png)
- Train and serve: 10 tests pass, spam F1 0.9237 (docs/evidence/tests.txt)
- Hardened image: non-root, read-only at run time, 592MB (docs/evidence/container.txt)
- Local scanning: secret, SAST, dependency and image gates, each shown to catch a planted problem (docs/evidence/scan.txt, scan-selftest.txt)

## In progress
- Terraform on AWS

## Planned
- README update with AWS

## Decisions
- skops + SHA-256 check, no pickle/joblib
- Deduplicate before the train/test split (5574 -> 5160)
- CI fails on HIGH/CRITICAL and any leaked secret
- Image gate fails only on fixable findings; 53 unfixed HIGH, 0 CRITICAL in the Debian base
- Read-only filesystem enforced at run time
- Kubernetes needs a NetworkPolicy-enforcing CNI, with blocked traffic shown
- Adversarial testing baseline is the scikit-learn model

## Pinned
- Python 3.14; Python packages in uv.lock
- Base images by digest in Dockerfile; scanners by digest in scripts/scanners.env

## Open issues
- Model hash is read from the same image as the model
- No auth or rate limit; threshold untuned

## Next command
git switch main && git pull
