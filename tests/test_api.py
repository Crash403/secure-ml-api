import os

import pytest
import skops.io as sio
from fastapi.testclient import TestClient
from sklearn.preprocessing import FunctionTransformer
from skops.io.exceptions import UntrustedTypesFoundException

from app.main import app
from app.model import load_model, sha256
from app.train import build_pipeline


@pytest.fixture
def artifact(tmp_path):
    texts = ["win free prize now", "free cash claim now", "see you at lunch", "call me later mum"]
    blob = sio.dumps(build_pipeline(min_df=1).fit(texts, [1, 1, 0, 0]))
    path = tmp_path / "model.skops"
    path.write_bytes(blob)
    return path, sha256(blob)


@pytest.fixture
def client(artifact, monkeypatch):
    monkeypatch.setenv("MODEL_PATH", str(artifact[0]))
    monkeypatch.setenv("MODEL_SHA256", artifact[1])
    with TestClient(app) as c:
        yield c


def test_predict(client):
    r = client.post("/predict", json={"text": "claim your free prize"})
    assert r.status_code == 200
    assert r.json()["label"] == "spam"


@pytest.mark.parametrize("body", [
    {}, {"text": ""}, {"text": "   "}, {"text": "a" * 1001},
    {"text": 5}, {"text": "hi", "extra": 1},
])
def test_rejects_bad_input(client, body):
    assert client.post("/predict", json=body).status_code == 422


def test_rejects_huge_body(client):
    assert client.post("/predict", content=b"a" * 20000).status_code == 413


def test_rejects_tampered_model(artifact):
    path, digest = artifact
    path.write_bytes(path.read_bytes() + b"x")
    with pytest.raises(RuntimeError, match="hash mismatch"):
        load_model(path, digest)


def test_rejects_untrusted_type(tmp_path):
    blob = sio.dumps(FunctionTransformer(func=os.system))
    path = tmp_path / "evil.skops"
    path.write_bytes(blob)
    with pytest.raises(UntrustedTypesFoundException):
        load_model(path, sha256(blob))  # correct hash, still refused


def test_metrics(client):
    client.post("/predict", json={"text": "claim your free prize"})
    client.post("/predict", json={"text": ""})
    body = client.get("/metrics").text
    assert 'api_predictions_total{label="spam"}' in body
    assert 'api_requests_total{status="422"}' in body
