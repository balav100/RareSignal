"""The RareSignal scoring service and browser workspace."""

import asyncio
import csv
import io
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal

import numpy as np
from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from rare.model import Lab

ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 1_500_000
MAX_ROWS = 2000
DetectorName = Literal["Isolation Forest", "One-Class SVM", "Random Forest", "Autoencoder"]
LOG = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app):
    app.state.lab = await run_in_threadpool(Lab.fit)
    app.state.scoring = asyncio.Semaphore(1)
    yield


app = FastAPI(title="RareSignal", version="0.1.0", lifespan=lifespan)


def parse_upload(content, features):
    reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig"), newline=""))
    headings = reader.fieldnames or []
    if set(headings) - {*features, "class"} or set(features) - set(headings) or len(headings) != len(set(headings)):
        raise ValueError("CSV headers must match the supported channels. Use the sample header as a template.")
    matrix = []
    for line, row in enumerate(reader, 2):
        if line > MAX_ROWS + 1:
            raise ValueError(f"Use at most {MAX_ROWS:,} rows per scoring request.")
        if None in row or None in row.values():
            raise ValueError(f"Line {line} has the wrong number of fields.")
        try:
            values = np.asarray([float(row[col]) if row[col].strip().lower() not in {"", "na"} else np.nan for col in features])
        except ValueError:
            raise ValueError(f"Line {line} contains a nonnumeric sensor reading.") from None
        if np.any(np.isinf(values)) or np.any(values < 0):
            raise ValueError(f"Line {line} contains a negative or infinite sensor reading.")
        if np.count_nonzero(np.isfinite(values)) < len(features) * 0.6:
            raise ValueError(f"Line {line} needs at least 60% of supported sensor readings.")
        matrix.append(values)
    if not matrix:
        raise ValueError("The CSV contains no readings.")
    return np.asarray(matrix)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/benchmark")
def benchmark(request: Request):
    return request.app.state.lab.summaries


@app.get("/api/sample.csv")
def sample_csv(request: Request):
    lab = request.app.state.lab
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow([*lab.features, "class"])
    for readings, label in zip(lab.test_examples, lab.test_example_labels):
        if np.count_nonzero(np.isfinite(readings)) >= len(lab.features) * 0.6:
            writer.writerow([*("" if np.isnan(value) else f"{value:.9g}" for value in readings), "pos" if label else "neg"])
    return Response(output.getvalue(), media_type="text/csv", headers={
        "Content-Disposition": 'attachment; filename="scania-aps-examples.csv"',
        "X-Content-Type-Options": "nosniff",
    })


@app.post("/api/score", openapi_extra={
    "requestBody": {"required": True, "content": {"text/csv": {"schema": {"type": "string", "format": "binary"}}}},
})
async def score(
    request: Request, response: Response, model: DetectorName,
    percentile: Annotated[float, Query(ge=0, le=100)],
):
    if request.headers.get("content-type", "").split(";")[0].lower() != "text/csv":
        raise HTTPException(415, "Send UTF-8 CSV with Content-Type: text/csv.")
    if request.app.state.scoring.locked():
        raise HTTPException(503, "Scoring is busy. Try again shortly.", headers={"Retry-After": "2"})
    async with request.app.state.scoring:
        body = bytearray()
        try:
            async with asyncio.timeout(15):
                async for chunk in request.stream():
                    if len(body) + len(chunk) > MAX_BYTES:
                        raise HTTPException(413, "Use a CSV no larger than 1.5 MB.")
                    body.extend(chunk)
        except TimeoutError:
            raise HTTPException(408, "Upload took longer than 15 seconds.") from None
        lab = request.app.state.lab
        try:
            values = await run_in_threadpool(parse_upload, bytes(body), lab.features)
            output = await run_in_threadpool(lab.inspect, model, values, percentile)
        except ValueError as error:
            LOG.info("score_rejected")
            raise HTTPException(422, str(error)) from None
        LOG.info("score_completed rows=%d", len(output))
    response.headers["Cache-Control"] = "no-store"
    return {"model": model, "percentile": round(percentile * 2) / 2, "results": output}


if (ROOT / "web" / "dist").is_dir():
    app.mount("/", StaticFiles(directory=ROOT / "web" / "dist", html=True))
