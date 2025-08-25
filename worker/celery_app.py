from celery import Celery
import os

BROKER = os.getenv("REDIS_URL", "redis://redis:6379/0")
app = Celery("pptgen", broker=BROKER, backend=BROKER, include=["tasks"])
