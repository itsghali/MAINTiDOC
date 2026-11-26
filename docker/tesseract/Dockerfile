FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV PATH="/opt/venv/bin:$PATH"

RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    tesseract-ocr-fra \
    tesseract-ocr-eng \
    python3 \
    python3-venv \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

RUN uv venv /opt/venv && \
    uv pip install --no-cache \
    pytesseract==0.3.13 \
    pillow==11.1.0 \
    psutil==7.0.0 \
    pyyaml==6.0.2

WORKDIR /workspace

CMD ["python3", "--version"]
