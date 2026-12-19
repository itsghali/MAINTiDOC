FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 \
    python3-pip \
    libgl1 \
    libglib2.0-0 \
    libgomp1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.12.23 /uv /uvx /bin/

# Install PyTorch with CUDA 12.4 + docTR
RUN uv pip install --system --no-cache \
    torch torchvision --index-url https://download.pytorch.org/whl/cu124 \
    "python-doctr[torch]==0.11.0" \
    pillow==11.1.0 \
    psutil==7.0.0 \
    pyyaml==6.0.2

RUN (getent group 1000 >/dev/null || groupadd --gid 1000 appuser) \
    && (id -u 1000 >/dev/null 2>&1 || useradd --uid 1000 --gid 1000 --create-home --shell /bin/sh appuser) \
    && mkdir -p /workspace \
    && chown 1000:1000 /workspace

WORKDIR /workspace
USER 1000:1000

CMD ["python3", "-c", "import torch, doctr; print('docTR ready, CUDA:', torch.cuda.is_available())"]

