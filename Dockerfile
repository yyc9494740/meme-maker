FROM docker.m.daocloud.io/library/python:3.11-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends fonts-wqy-zenhei \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY . .
RUN pip install --no-cache-dir fastapi uvicorn pillow python-multipart requests

ENV MEME_HOST=0.0.0.0 \
    MEME_PORT=8081 \
    MEME_OUTPUT_DIR=/output
EXPOSE 8081

CMD ["python3", "run.py"]
