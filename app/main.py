import logging
import time

from fastapi import FastAPI, HTTPException, Request, Response
from prometheus_client import (CONTENT_TYPE_LATEST, Counter, Histogram,
                               generate_latest)
from pydantic import BaseModel
from pythonjsonlogger import jsonlogger

# --- Logs structurés (JSON) ---
handler = logging.StreamHandler()
handler.setFormatter(jsonlogger.JsonFormatter("%(asctime)s %(levelname)s %(message)s"))
logger = logging.getLogger("api")
logger.addHandler(handler)
logger.setLevel(logging.INFO)

# --- Métriques Prometheus ---
REQUESTS = Counter("http_requests_total", "Total requests", ["method", "path", "status"])
LATENCY = Histogram("http_request_duration_seconds", "Request latency", ["path"])

app = FastAPI(title="DevOps Tasks API")
tasks: dict[int, dict] = {}


class Task(BaseModel):
    title: str
    done: bool = False


@app.middleware("http")
async def observe(request: Request, call_next):
    start = time.time()
    try:
        response = await call_next(request)
    except Exception:
        logger.exception("unhandled error", extra={"path": request.url.path})
        raise
    duration = time.time() - start
    REQUESTS.labels(request.method, request.url.path, response.status_code).inc()
    LATENCY.labels(request.url.path).observe(duration)
    logger.info("request", extra={"method": request.method, "path": request.url.path,
                                  "status": response.status_code,
                                  "duration_ms": round(duration * 1000, 2)})
    return response


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/tasks")
def list_tasks():
    return list(tasks.values())


@app.post("/tasks", status_code=201)
def create_task(task: Task):
    task_id = len(tasks) + 1
    tasks[task_id] = {"id": task_id, **task.model_dump()}
    return tasks[task_id]


@app.get("/tasks/{task_id}")
def get_task(task_id: int):
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="Task not found")
    return tasks[task_id]


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int):
    if tasks.pop(task_id, None) is None:
        raise HTTPException(status_code=404, detail="Task not found")