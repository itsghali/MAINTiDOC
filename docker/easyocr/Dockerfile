FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 \
    python3-pip \
    libgl1 \
    libglib2.0-0 \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Install PyTorch with CUDA 12.4 + EasyOCR
RUN uv pip install --system --no-cache \
    torch torchvision --index-url https://download.pytorch.org/whl/cu124 \
    easyocr==1.7.2 \
    pillow==11.1.0 \
    psutil==7.0.0 \
    pyyaml==6.0.2

WORKDIR /workspace

CMD ["python3", "-c", "import torch, easyocr; print('EasyOCR ready, CUDA:', torch.cuda.is_available())"]

