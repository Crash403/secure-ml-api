import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from pydantic import BaseModel, ConfigDict, Field
from starlette.responses import JSONResponse

from app.metrics import instrument, record
from app.model import load_model

MAX_BODY = 16 * 1024


class BodyLimit:
    """Reject big bodies before they are parsed, including chunked ones."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        body, more = b"", True
        while more:
            msg = await receive()
            if msg["type"] == "http.disconnect":
                return
            body += msg.get("body", b"")
            more = msg.get("more_body", False)
            if len(body) > MAX_BODY:
                resp = JSONResponse({"detail": "body too large"}, status_code=413)
                return await resp(scope, receive, send)
        sent = False

        async def replay():
            nonlocal sent
            if sent:
                return await receive()
            sent = True
            return {"type": "http.request", "body": body, "more_body": False}

        await self.app(scope, replay, send)


class PredictIn(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)
    text: str = Field(min_length=1, max_length=1000)


class PredictOut(BaseModel):
    label: str
    spam_probability: float


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Fails closed: no hash or bad hash means the app does not start
    app.state.model = load_model(
        Path(os.environ.get("MODEL_PATH", "models/model.skops")),
        os.environ["MODEL_SHA256"],
    )
    yield


app = FastAPI(title="secure-ml-api", lifespan=lifespan)
app.add_middleware(BodyLimit)
instrument(app)


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.post("/predict", response_model=PredictOut)
def predict(payload: PredictIn, request: Request):
    prob = float(request.app.state.model.predict_proba([payload.text])[0][1])
    label = "spam" if prob >= 0.5 else "ham"
    record(label, prob)
    return PredictOut(label=label, spam_probability=round(prob, 4))
