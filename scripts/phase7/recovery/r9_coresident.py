"""Run the CUDA reranker bench while an experiment-owned Qwen server holds the GPU (co-residency check)."""
import os, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from r9_compare import OUT, STORES, start_ollama, stop_ollama

py312 = Path(os.environ["APPDATA"]) / "uv/python/cpython-3.12.15-windows-x86_64-none/python.exe"
root = Path(__file__).resolve().parents[3]
proc = start_ollama("11435", STORES["qwen"], None, OUT / "logs/ollama-qwen-coresident.log")
try:
    env = dict(os.environ, PYTHONPATH=f"{root / 'src'};C:/models/runtimes/maintidoc-ml-py312/site-packages", HF_HUB_OFFLINE="1")
    raise SystemExit(subprocess.call([str(py312), str(Path(__file__).parent / "r9_rerank_bench.py"), "--co-resident-qwen"], env=env))
finally:
    stop_ollama(proc)
