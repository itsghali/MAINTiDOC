FROM nvidia/cuda:12.2.2-cudnn8-runtime-ubuntu22.04

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV PATH="/opt/venv/bin:$PATH"
ENV LD_LIBRARY_PATH="/usr/lib/x86_64-linux-gnu:/usr/local/cuda-12.2/targets/x86_64-linux/lib:$LD_LIBRARY_PATH"

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    libgomp1 \
    curl \
    ca-certificates \
    git \
    && rm -rf /var/lib/apt/lists/*

# Create unversioned SONAME symlinks required by Paddle dynamic loader
RUN ln -sf /usr/local/cuda-12.2/targets/x86_64-linux/lib/libcublas.so.12 /usr/lib/x86_64-linux-gnu/libcublas.so && \
    ln -sf /usr/local/cuda-12.2/targets/x86_64-linux/lib/libcublasLt.so.12 /usr/lib/x86_64-linux-gnu/libcublasLt.so && \
    ln -sf /usr/local/cuda-12.2/targets/x86_64-linux/lib/libcudart.so.12 /usr/lib/x86_64-linux-gnu/libcudart.so && \
    ln -sf /usr/lib/x86_64-linux-gnu/libcudnn.so.8 /usr/lib/x86_64-linux-gnu/libcudnn.so

COPY --from=ghcr.io/astral-sh/uv:0.12.23 /uv /uvx /bin/
ENV UV_PYTHON_INSTALL_DIR=/opt/uv-python

# Use uv to install Python 3.11 and create venv
RUN uv python install 3.11 && \
    uv venv /opt/venv --python 3.11 && \
    uv pip install --no-cache \
    setuptools \
    https://paddle-wheel.bj.bcebos.com/2.6.1/linux/linux-gpu-cuda12.0-cudnn8.9-mkl-gcc12.2-avx/paddlepaddle_gpu-2.6.1.post120-cp311-cp311-linux_x86_64.whl \
    paddleocr==2.9.1 \
    pillow==11.1.0 \
    psutil==7.0.0 \
    pyyaml==6.0.2

RUN (getent group 1000 >/dev/null || groupadd --gid 1000 appuser) \
    && (id -u 1000 >/dev/null 2>&1 || useradd --uid 1000 --gid 1000 --create-home --shell /bin/sh appuser) \
    && mkdir -p /workspace \
    && chown 1000:1000 /workspace \
    && chmod -R a+rX /opt/uv-python /opt/venv

WORKDIR /workspace
USER 1000:1000

CMD ["python3", "-c", "import paddle; print('Paddle version:', paddle.__version__, 'CUDA compiled:', paddle.is_compiled_with_cuda(), 'Device count:', paddle.device.cuda.device_count())"]
