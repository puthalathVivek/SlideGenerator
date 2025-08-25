FROM python:3.12-alpine

WORKDIR /workspace

RUN apk add --no-cache gcc musl-dev libffi-dev openssl-dev

COPY requirements.txt /workspace/requirements.txt
RUN pip install --no-cache-dir -r /workspace/requirements.txt

COPY . /workspace

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
