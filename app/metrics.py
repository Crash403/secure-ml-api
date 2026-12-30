import time

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from starlette.responses import Response

REQUESTS = Counter("api_requests_total", "Predict requests", ["status"])
LATENCY = Histogram("api_request_seconds", "Predict latency",
                    buckets=(.0005, .001, .002, .003, .004, .005, .01, .025, .05, .1, .25, .5, 1, 2.5))
PREDICTIONS = Counter("api_predictions_total", "Predictions by label", ["label"])
PROBABILITY = Histogram("api_spam_probability", "Predicted spam probability",
                        buckets=(.1, .2, .3, .4, .5, .6, .7, .8, .9, 1.0))


def record(label: str, probability: float) -> None:
    PREDICTIONS.labels(label).inc()
    PROBABILITY.observe(probability)


def instrument(app) -> None:
    for label in ("spam", "ham"):
        PREDICTIONS.labels(label)
    for status in ("200", "413", "422", "500"):
        REQUESTS.labels(status)

    @app.middleware("http")
    async def observe(request, call_next):
        if request.url.path != "/predict":
            return await call_next(request)
        start, status = time.perf_counter(), 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            REQUESTS.labels(str(status)).inc()
            LATENCY.observe(time.perf_counter() - start)

    @app.get("/metrics")
    def metrics():
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
