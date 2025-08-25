# SlideGenerator

SlideGenerator is a microservices-based application designed to generate PowerPoint presentations (`.pptx`) using an API and background workers. It leverages Celery for task management and provides a scalable architecture for slide generation.

---

## Project Structure

```
.
├── README.md
├── api                # FastAPI service exposing endpoints
│   ├── Dockerfile
│   ├── __init__.py
│   ├── caching.py
│   ├── generated      # Stores API-side generated artifacts
│   ├── main.py        # FastAPI entrypoint
│   ├── requirements.txt
│   ├── settings.py
│   └── tasks_client.py
├── docker-compose.yml  # Orchestrates API, worker, and broker services
├── generated           # Stores final generated PPTX files
│   ├── *.pptx
├── test1.pptx          # Example presentation
├── test2.pptx
├── test3.pptx
└── worker              # Worker service processing tasks
    ├── Dockerfile
    ├── __init__.py
    ├── celery_app.py   # Celery app definition
    ├── generated       # Worker-side temp files
    ├── llm_service.py  # LLM integration logic
    ├── ppt_builder.py  # PPTX builder logic
    ├── requirements.txt
    └── tasks.py        # Task definitions
```

---

## Features

* **FastAPI-based API** for requesting slide generation.
* **Celery workers** for asynchronous task processing.
* **LLM integration** for generating slide content.
* **Scalable microservices** with Docker and docker-compose.
* **Caching support** for reusing previously generated content.

---

## Getting Started

### Prerequisites

* Docker & Docker Compose installed
* Python 3.12+ (for local development without Docker)

### Setup & Run

1. Clone the repository:

   ```bash
   git clone git@github.com:puthalathVivek/SlideGenerator.git
   cd SlideGenerator
   ```

2. Start the services with Docker Compose:

   ```bash
   docker-compose up --build
   ```

3. Update the token in .env file:

4. Submit a slide generation request via API.

---

## Development

* **API service** (`/api`) runs FastAPI.
* **Worker service** (`/worker`) consumes tasks from the message broker.
* Use `docker-compose logs -f` to monitor activity.

---

## Generated Files

* Generated `.pptx` files are stored in the `generated/` directory at the root level.
* Example files (`test1.pptx`, `test2.pptx`, `test3.pptx`) are included.

---

## Future Improvements

* Add authentication/authorization for API endpoints.
* Support for different presentation templates.
* Multi-language slide generation.
* Cloud storage integration for generated files.
* Add kafka and mongo for scalable architecture

---


## Sample curl 
```commandline
curl --location 'http://localhost:8000/jobs' \
--header 'Content-Type: application/json' \
--data '{
    "topic": "Influence of ai in life science job market",
    "num_slides": 5,
    "slide_mix": [
        "title",
        "bullets",
        "content_image",
        "two_column",
        "bullets"
    ],
    "include_image_suggestions": true,
    "theme": {
        "primary_color": "#0A84FF",
        "text_color": "#1C1C1E",
        "font_family": "Arial"
    }
}'
```
Response 
```commandline
{
    "job_id": "74d21c173b5dab3c19ba0272787b7377b9e52fdfd79dad7a6aa4bd4b7dd4c617",
    "status": "queued"
}
```

Sample curl

```commandline
curl --location 'http://localhost:8000/jobs/74d21c173b5dab3c19ba0272787b7377b9e52fdfd79dad7a6aa4bd4b7dd4c617'
```

Response

```commandline
{
    "status": "done",
    "download_url": "/download/74d21c173b5dab3c19ba0272787b7377b9e52fdfd79dad7a6aa4bd4b7dd4c617"
}
```

Sample curl 

```commandline
curl --location 'http://localhost:8000/download/74d21c173b5dab3c19ba0272787b7377b9e52fdfd79dad7a6aa4bd4b7dd4c617' -o test1.pptx
```