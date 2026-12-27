# Progress
## Stages
- [x] 1 train + serve: 10 tests pass, spam F1 0.9237 (docs/evidence/stage1.txt)
- [x] 2 hardened image (docs/evidence/stage2.txt)
- [ ] 3-10
## Decisions
- skops + SHA-256 check, no pickle/joblib
- Deduplicate before split (5574 -> 5160)
- CI fails on HIGH/CRITICAL and any leaked secret
- Read-only FS enforced at runtime
- Minikube with a NetworkPolicy-enforcing CNI; show blocked traffic
- Stage 9 baseline = Stage 1 sklearn model
## Pinned
Python 3.14, scikit-learn 1.10.0, skops 0.16.0, fastapi 0.168.0,
pydantic 2.14.4, uvicorn 0.56.0, pytest 9.2.0, httpx2 2.18.1 (see uv.lock)
## Open issues
- Model hash sits beside the model
- No auth or rate limit; threshold untuned
- Docker socket permission (check before Stage 2)
## Next command
Stage 3: local scanning
