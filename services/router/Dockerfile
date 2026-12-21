FROM python:3.11-slim

WORKDIR /app

RUN pip install --no-cache-dir fastapi uvicorn httpx pydantic

COPY services/router/router.py /app/router.py

EXPOSE 8001

CMD ["uvicorn", "router:app", "--host", "0.0.0.0", "--port", "8001"]
