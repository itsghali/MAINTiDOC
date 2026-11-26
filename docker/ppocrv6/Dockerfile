FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV PATH="/opt/venv/bin:$PATH"

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    libgomp1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Create isolated venv with uv and install paddlepaddle & paddleocr
RUN uv venv /opt/venv && \
    uv pip install --no-cache \
    setuptools \
    paddlepaddle==3.0.0b2 \
    paddleocr==2.9.1 \
    pillow==11.1.0 \
    psutil==7.0.0 \
    pyyaml==6.0.2

WORKDIR /workspace

CMD ["python3", "-c", "import paddleocr; print('PaddleOCR ready')"]
