import logging
import os
import time

from fastapi import FastAPI, HTTPException, Request, Response
from opentelemetry import trace
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel, Field
from pythonjsonlogger.json import JsonFormatter


handler = logging.StreamHandler()
handler.setFormatter(
    JsonFormatter(
        "%(asctime)s %(levelname)s %(message)s %(method)s %(path)s "
        "%(status)s %(duration_ms)s %(trace_id)s"
    )
)
logger = logging.getLogger("api")
if not logger.handlers:
    logger.addHandler(handler)
logger.setLevel(logging.INFO)
logger.propagate = False

REQUESTS = Counter(
    "http_requests_total", "Total HTTP requests", ["method", "path", "status"]
)
LATENCY = Histogram("http_request_duration_seconds", "HTTP request latency", ["path"])

app = FastAPI(title="DevOps Tasks API", version="1.0.0")
tasks: dict[int, dict] = {}


class Task(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    done: bool = False


def configure_tracing() -> None:
    if os.getenv("OTEL_TRACES_EXPORTER", "none").lower() == "none":
        return

    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor

    resource = Resource.create(
        {"service.name": os.getenv("OTEL_SERVICE_NAME", "devops-project-api")}
    )
    provider = TracerProvider(resource=resource)
    endpoint = os.getenv("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT")
    if not endpoint:
        base = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4318")
        endpoint = f"{base.rstrip('/')}/v1/traces"
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=endpoint)))
    trace.set_tracer_provider(provider)
    FastAPIInstrumentor.instrument_app(app)


@app.middleware("http")
async def observe(request: Request, call_next):
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        span_context = trace.get_current_span().get_span_context()
        trace_id = f"{span_context.trace_id:032x}" if span_context.is_valid else None
        logger.exception(
            "unhandled error",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status": 500,
                "duration_ms": round((time.perf_counter() - start) * 1000, 2),
                "trace_id": trace_id,
            },
        )
        raise

    duration = time.perf_counter() - start
    route = request.scope.get("route")
    route_path = getattr(route, "path", None)
    path = route_path or request.url.path
    status = response.status_code
    metric_path = route_path or "unmatched"
    REQUESTS.labels(request.method, metric_path, status).inc()
    LATENCY.labels(metric_path).observe(duration)

    span_context = trace.get_current_span().get_span_context()
    trace_id = f"{span_context.trace_id:032x}" if span_context.is_valid else None
    logger.info(
        "request",
        extra={
            "method": request.method,
            "path": path,
            "status": status,
            "duration_ms": round(duration * 1000, 2),
            "trace_id": trace_id,
        },
    )
    return response


@app.get("/health", tags=["system"])
def health():
    return {"status": "ok"}


@app.get("/metrics", tags=["system"])
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/tasks", tags=["tasks"])
def list_tasks():
    return list(tasks.values())


@app.post("/tasks", status_code=201, tags=["tasks"])
def create_task(task: Task):
    task_id = max(tasks, default=0) + 1
    tasks[task_id] = {"id": task_id, **task.model_dump()}
    return tasks[task_id]


@app.get("/tasks/{task_id}", tags=["tasks"])
def get_task(task_id: int):
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="Task not found")
    return tasks[task_id]


@app.delete("/tasks/{task_id}", status_code=204, tags=["tasks"])
def delete_task(task_id: int):
    if tasks.pop(task_id, None) is None:
        raise HTTPException(status_code=404, detail="Task not found")


configure_tracing()
