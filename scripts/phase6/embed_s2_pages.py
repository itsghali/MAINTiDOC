"""Encode the P6-S2 pages and queries with the local BGE-M3 model on CUDA."""

from importlib.metadata import version
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2] / "src"))
from maintidoc.config import get_runtime_settings as _runtime_settings  # noqa: E402
MODEL_ROOT = _runtime_settings().model_root  # configured model root (MAINTIDOC_MODEL_ROOT)
import json
from pathlib import Path
import sys
from time import monotonic

from maintidoc.security.outbound import helper_offline


def encode(request):
    from filelock import FileLock
    import torch
    from sentence_transformers import SentenceTransformer

    root = MODEL_ROOT.resolve(strict=True)
    path = Path(request["path"]).resolve(strict=True)
    if not path.is_relative_to(root) or any(version(k) != v for k, v in request["versions"].items()):
        raise ValueError("Unexpected model location or worker version")
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA unavailable")

    with FileLock(str(root / "locks/maintidoc-gpu.lock"), timeout=60):
        torch.manual_seed(42)
        torch.cuda.reset_peak_memory_stats()
        start = monotonic()
        model = SentenceTransformer(str(path), device="cuda", local_files_only=True,
                                    model_kwargs={"use_safetensors": True})
        model.max_seq_length = request["max_length"]
        if model.device.type != "cuda":
            raise RuntimeError("BGE-M3 did not load on CUDA")
        loaded = monotonic()
        vectors = model.encode(request["texts"], batch_size=request["batch_size"],
                               normalize_embeddings=True, show_progress_bar=False).tolist()
        torch.cuda.synchronize()
        return {"vectors": vectors, "execution": {
            "device": torch.cuda.get_device_name(0), "cpu_fallback": False,
            "load_seconds": loaded - start, "encode_seconds": monotonic() - loaded,
            "peak_allocated_bytes": torch.cuda.max_memory_allocated(),
        }}


if __name__ == "__main__":
    from contextlib import redirect_stdout

    helper_offline()
    try:
        with redirect_stdout(sys.stderr):
            response = encode(json.load(sys.stdin))
    except Exception as error:
        response = {"error": type(error).__name__}
    print(json.dumps(response))
