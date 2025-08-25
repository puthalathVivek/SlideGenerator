from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import Literal, List, Optional
import os, json, time, hashlib
from caching import redis, STATUS_KEY, RESULT_KEY, request_hash, cache_get
from tasks_client import celery

app = FastAPI(title="LLM PPT Generator", version="1.0")

SlideLayout = Literal["title", "bullets", "two_column", "content_image"]


class Theme(BaseModel):
    primary_color: str = "#2563EB"
    text_color: str = "#111827"
    font_family: str = "Calibri"


class JobCreate(BaseModel):
    topic: Optional[str] = Field(default=None, description="Presentation topic")
    custom_content: Optional[str] = Field(default=None, description="Bypass LLM if provided")
    num_slides: int = Field(6, ge=1, le=20)
    slide_mix: Optional[List[SlideLayout]] = None
    include_image_suggestions: bool = True
    theme: Theme = Theme()


@app.get("/health")
async def health():
    ok = redis.ping()
    return {"status": "ok", "redis": ok}


@app.post("/jobs")
async def create_job(req: JobCreate):
    if not req.topic and not req.custom_content:
        raise HTTPException(400, "Provide either 'topic' or 'custom_content'")

    payload = req.model_dump()
    h = request_hash(payload)

    # If identical request seen before, short-circuit with cached file
    cached_file = cache_get(h)
    if cached_file and os.path.exists(cached_file):
        return {"job_id": None, "status": "done", "cached": True, "download_url": f"/download/by-path?h={h}"}

    raw = json.dumps(payload, sort_keys=True)
    job_id = hashlib.sha256(f"{time.time()}:{raw}".encode()).hexdigest()

    redis.set(STATUS_KEY.format(job_id), json.dumps({"status": "queued"}), ex=86400)
    celery.send_task("worker.tasks.generate_job", args=[job_id, payload, h])

    return {"job_id": job_id, "status": "queued"}


@app.get("/jobs/{job_id}")
async def job_status(job_id: str):
    raw = redis.get(STATUS_KEY.format(job_id))
    if not raw:
        raise HTTPException(404, "Unknown job_id")
    data = json.loads(raw)
    if data.get("status") == "done":
        res = json.loads(redis.get(RESULT_KEY.format(job_id)) or '{}')
        fpath = res.get("file_path")
        if fpath and os.path.exists(fpath):
            data["download_url"] = f"/download/{job_id}"
    return data


@app.get("/download/{job_id}")
async def download(job_id: str):
    res_json = redis.get(RESULT_KEY.format(job_id))
    if not res_json:
        raise HTTPException(404, "Result not found in Redis")

    res = json.loads(res_json)
    fpath = res.get("file_path")

    if not fpath or not os.path.exists(fpath):
        raise HTTPException(404, "File not found or not ready")

    fname = os.path.basename(fpath)

    return FileResponse(
        path=fpath,
        filename=fname,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        headers={
            "Content-Disposition": f'attachment; filename="{fname}"'
        }
    )


@app.get("/download/by-path")
async def download_cached(h: str):
    fpath = cache_get(h)
    if not fpath or not os.path.exists(fpath):
        raise HTTPException(404, "Cached file not found")
    fname = os.path.basename(fpath)
    return FileResponse(
        fpath,
        filename=fname,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation"
    )
