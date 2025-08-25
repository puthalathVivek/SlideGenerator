from celery import Celery
from settings import settings

celery = Celery("pptgen-client", broker=settings.redis_url, backend=settings.redis_url)
