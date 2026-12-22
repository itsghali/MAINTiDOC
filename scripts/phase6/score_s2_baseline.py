"""Score a partition's candidate unions with the original local reranker on CUDA."""

import json
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2] / "src"))
from maintidoc.config import get_runtime_settings as _runtime_settings  # noqa: E402
MODEL_ROOT = _runtime_settings().model_root  # configured model root (MAINTIDOC_MODEL_ROOT)
from importlib.metadata import version
from pathlib import Path
import sys
from contextlib import redirect_stdout
from time import monotonic

from maintidoc.security.outbound import helper_offline


def score(request):
    from filelock import FileLock
    from sentence_transformers import CrossEncoder
    import torch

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
        model = CrossEncoder(str(path), device="cuda", local_files_only=True, max_length=1024)
        if next(model.model.parameters()).device.type != "cuda":
            raise RuntimeError("Reranker did not load on CUDA")
        torch.cuda.synchronize()
        load_seconds = monotonic() - start
        rows = []
        for query in request["queries"]:
            start = monotonic()
            pairs = [(query["question"], text) for text in query["texts"]]
            scores = model.predict(pairs, batch_size=4, show_progress_bar=False).tolist()
            torch.cuda.synchronize()
            rows.append({"id": query["id"], "scores": scores, "seconds": monotonic() - start})
        return {"rows": rows, "execution": {"device": torch.cuda.get_device_name(0), "cpu_fallback": False,
                                             "load_seconds": load_seconds,
                                             "peak_allocated_bytes": torch.cuda.max_memory_allocated()}}


if __name__ == "__main__":
    helper_offline()
    request = json.load(sys.stdin)
    with redirect_stdout(sys.stderr):
        result = score(request)
    print(json.dumps(result, allow_nan=False))
