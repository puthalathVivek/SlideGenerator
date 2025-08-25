import os, json
from celery import states
from celery_app import app
from redis import Redis
from llm_service import generate_slide_plan
from ppt_builder import build_presentation

BROKER = os.getenv("REDIS_URL", "redis://redis:6379/0")
redis = Redis.from_url(BROKER, decode_responses=True)

STATUS_KEY = "pptgen:status:{}"
RESULT_KEY = "pptgen:result:{}"
CACHE_PREFIX = "pptgen:cache:"
OUTPUT_DIR = "/workspace/generated"


@app.task(name="worker.tasks.generate_job", bind=True)
def generate_job(self, job_id: str, payload: dict, cache_hash: str):
    try:
        redis.set(STATUS_KEY.format(job_id), json.dumps({"status": "processing"}), ex=86400)

        slides = generate_slide_plan(
            topic=payload.get("topic") or "Untitled",
            num_slides=payload.get("num_slides", 6),
            include_images=payload.get("include_image_suggestions", True),
            custom_content=payload.get("custom_content"),
            slide_mix=payload.get("slide_mix"),
            theme=payload.get("theme")
        )

        file_path = build_presentation(slides, payload.get("theme", {}), OUTPUT_DIR)

        redis.set(RESULT_KEY.format(job_id), json.dumps({"file_path": file_path}), ex=86400)
        redis.setex(CACHE_PREFIX + cache_hash, int(os.getenv("CACHE_TTL_SECONDS", "86400")), file_path)
        redis.set(STATUS_KEY.format(job_id), json.dumps({"status": "done"}), ex=86400)

    except Exception as e:
        redis.set(STATUS_KEY.format(job_id), json.dumps({"status": "failed", "error": str(e)}), ex=86400)
        self.update_state(state=states.FAILURE, meta={"exc": str(e)})
        raise
