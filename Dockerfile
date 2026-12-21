FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
ARG CORE_REQUIREMENTS=requirements-container.txt
COPY ${CORE_REQUIREMENTS} /tmp/model-requirements.txt
COPY requirements-api.txt /tmp/api-requirements.txt
RUN pip install --no-cache-dir -r /tmp/model-requirements.txt -r /tmp/api-requirements.txt
COPY src/ /app/src/
COPY api.py /app/api.py
COPY configs/ /app/configs/
# Do not bake raw data, serialized model artifacts or local tracking DBs into the image.
EXPOSE 8000
# Bind host publishing to 127.0.0.1 with docker run -p 127.0.0.1:8000:8000.
CMD ["python","-m","uvicorn","api:app","--host","0.0.0.0","--port","8000"]
