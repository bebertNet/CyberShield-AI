"""Local-only FastAPI deployment. Launch on 127.0.0.1:8000."""
from contextlib import asynccontextmanager
from pathlib import Path
import logging

from fastapi import FastAPI, HTTPException, Query, Request
from starlette.concurrency import run_in_threadpool

from src.deployment import ROOT, DEFAULT_CONFIG, DeploymentService, InputError
from src.inference import load_model

log = logging.getLogger(__name__)


def create_app(root=ROOT, config_path=DEFAULT_CONFIG, loader=load_model):
    @asynccontextmanager
    async def lifespan(app):
        app.state.service = await run_in_threadpool(DeploymentService, Path(root), Path(config_path), loader)
        yield

    app = FastAPI(
        title="CyberShield AI", version="1.0.0",
        description="Offline UNSW-NB15 batch scoring. Human review only; no automatic blocking. "
                    "Use this service locally with authorized data. Results and stored experiment history are aggregate-only.",
        lifespan=lifespan,
    )

    def service(request):
        return request.app.state.service

    async def run(svc, data, threshold, source):
        try:
            return await run_in_threadpool(svc.run, data, threshold, source)
        except InputError as exc:
            raise HTTPException(422, detail=str(exc)) from exc
        except Exception as exc:
            log.exception("Batch scoring failed")
            raise HTTPException(500, detail="Batch scoring failed; inspect local logs.") from exc

    @app.get("/health", tags=["Model service"])
    def health(request: Request):
        svc = service(request)
        return {"status": "ready", "model": svc.meta["model"],
                "artifact_sha256": svc.meta["artifact_sha256"]}

    @app.get("/v1/model", tags=["Model service"])
    def model(request: Request):
        return service(request).model_info()

    @app.post("/v1/predict/local", tags=["Inference"],
              summary="Score the authorized local official test CSV")
    async def local(request: Request, threshold: float | None = Query(None, ge=0, le=1)):
        svc = service(request)
        try:
            data = await run_in_threadpool(svc.local_data)
        except InputError as exc:
            raise HTTPException(422, detail=str(exc)) from exc
        except FileNotFoundError as exc:
            raise HTTPException(404, detail=str(exc)) from exc
        return await run(svc, data, threshold, "local_test")

    @app.post("/v1/predict/csv", tags=["Inference"],
              summary="Score a UTF-8 CSV sent as the raw text/csv request body",
              openapi_extra={"requestBody": {"required": True, "content": {
                  "text/csv": {"schema": {"type": "string", "format": "binary"}}}}})
    async def upload(request: Request, threshold: float | None = Query(None, ge=0, le=1)):
        svc = service(request)
        content_type = request.headers.get("content-type", "").split(";")[0].lower().strip()
        if content_type != "text/csv":
            raise HTTPException(415, detail="Send the raw CSV with Content-Type: text/csv.")
        raw = bytearray()
        async for chunk in request.stream():
            if len(raw) + len(chunk) > svc.config.max_upload_bytes:
                raise HTTPException(413, detail="CSV exceeds configured upload limit.")
            raw.extend(chunk)
        return await run(svc, bytes(raw), threshold, "uploaded_csv")

    @app.get("/v1/runs", tags=["Experiment tracking"],
             summary="Read recent aggregate experiment runs")
    def runs(request: Request, limit: int = Query(20, ge=1, le=100)):
        return {"runs": service(request).tracker.recent(limit)}

    return app


app = create_app()
