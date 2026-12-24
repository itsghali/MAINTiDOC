"""Run one reranker-head optimization step on a synthetic pair in the offline CUDA worker."""

from contextlib import redirect_stdout
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2] / "src"))
from maintidoc.config import get_runtime_settings as _runtime_settings  # noqa: E402
MODEL_ROOT = _runtime_settings().model_root  # configured model root (MAINTIDOC_MODEL_ROOT)
from importlib.metadata import version
import json
from pathlib import Path
import sys
from time import perf_counter


def probe(request):
    from filelock import FileLock
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    root = MODEL_ROOT.resolve(strict=True)
    model_path = Path(request["path"]).resolve(strict=True)
    if not model_path.is_relative_to(root) or any(version(k) != v for k, v in request["versions"].items()):
        raise ValueError("Unexpected model location or worker version")
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA unavailable")

    with FileLock(str(root / "locks/maintidoc-gpu.lock"), timeout=60):
        torch.manual_seed(42)
        torch.cuda.reset_peak_memory_stats()
        tokenizer = AutoTokenizer.from_pretrained(model_path, local_files_only=True)
        model = AutoModelForSequenceClassification.from_pretrained(
            model_path, local_files_only=True, use_safetensors=True,
        ).to("cuda")
        model.base_model.requires_grad_(False)
        model.train()
        parameters = [parameter for parameter in model.parameters() if parameter.requires_grad]
        if not parameters or model.config.num_labels != 1:
            raise ValueError("Expected a trainable scoring head with one logit per pair")

        question = "Quel pictogramme a été imprimé sur la boîte A ?"
        passages = ["Un cercle violet figure sur la boîte A.", "Un carré bleu figure sur la boîte B."]
        batch = tokenizer([question] * len(passages), passages, padding="max_length", truncation=True,
                          max_length=request["max_length"], return_tensors="pt").to("cuda")
        optimizer = torch.optim.AdamW(parameters, lr=1e-4, weight_decay=0.0)
        initial_parameters = [parameter.detach().clone() for parameter in parameters]

        torch.cuda.synchronize()
        start = perf_counter()
        scores = model(**batch).logits.flatten()
        loss = torch.nn.functional.softplus(scores[1] - scores[0])
        loss.backward()
        gradient_norm = torch.nn.utils.clip_grad_norm_(parameters, max_norm=1.0, error_if_nonfinite=True)
        optimizer.step()
        torch.cuda.synchronize()
        elapsed = perf_counter() - start
        if not torch.isfinite(loss).item() or gradient_norm.item() <= 0 or all(
            torch.equal(before, after) for before, after in zip(initial_parameters, parameters, strict=True)
        ):
            raise RuntimeError("The synthetic step did not produce a finite loss and update the head")

        return {"status": "SYNTHETIC_STEP_PASSED", "device": torch.cuda.get_device_name(0),
                "model_dtype": str(parameters[0].dtype), "trainable_parameters": sum(p.numel() for p in parameters),
                "total_parameters": sum(p.numel() for p in model.parameters()), "trainable_scope": "scoring_head",
                "pairs": len(passages), "sequence_length": batch["input_ids"].shape[1], "steps": 1,
                "loss": loss.item(), "gradient_norm": gradient_norm.item(), "step_seconds": elapsed,
                "peak_allocated_bytes": torch.cuda.max_memory_allocated(),
                "peak_reserved_bytes": torch.cuda.max_memory_reserved()}


if __name__ == "__main__":
    from maintidoc.security.outbound import helper_offline

    helper_offline()
    try:
        with redirect_stdout(sys.stderr):
            result = probe(json.load(sys.stdin))
    except (OSError, RuntimeError, ValueError) as error:
        result = {"status": "SYNTHETIC_STEP_FAILED", "error": str(error)}
    print(json.dumps(result, allow_nan=False))
