"""R9-B experiment-only CUDA fp16 reranker server (JSON lines over stdin/stdout).

Keeps bge-reranker-v2-m3 resident on CUDA in fp16, in memory only (nothing written to the
model store). Scoring mirrors cpu_worker.predict_rerank_scores: length-grouped batches of 4,
original order restored. Run under the cp312 interpreter with the C:/models runtime on PYTHONPATH.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import sys
from time import perf_counter

SNAPSHOTS = Path("C:/models/huggingface/hub/models--BAAI--bge-reranker-v2-m3/snapshots")


def load(torch):
    """Assemble the model on meta, then load fp16 weights straight to CUDA (no CPU fp32 copy)."""
    from safetensors import safe_open
    from transformers import AutoConfig, AutoModelForSequenceClassification, AutoTokenizer
    path = next(SNAPSHOTS.iterdir())
    cfg = AutoConfig.from_pretrained(path, local_files_only=True)
    with torch.device("meta"):
        model = AutoModelForSequenceClassification.from_config(cfg)
    state = {}
    with safe_open(str(path / "model.safetensors"), framework="pt", device="cpu") as f:
        for key in f.keys():
            state[key] = f.get_tensor(key).to("cuda", dtype=torch.float16)
    res = model.load_state_dict(state, strict=True, assign=True)
    del state
    for name, buf in list(model.named_buffers()):  # non-persistent buffers are not in the checkpoint
        if buf.is_meta:
            owner, attr = name.rsplit(".", 1)
            if attr == "position_ids":
                new = torch.arange(cfg.max_position_embeddings, device="cuda").expand((1, -1))
            elif attr == "token_type_ids":
                new = torch.zeros((1, cfg.max_position_embeddings), dtype=torch.long, device="cuda")
            else:
                raise SystemExit("unexpected meta buffer " + name)
            model.get_submodule(owner).register_buffer(attr, new, persistent=False)
    return path, model.eval(), AutoTokenizer.from_pretrained(path, local_files_only=True), res


def main() -> int:
    import gc
    import torch
    torch.backends.cudnn.enabled = False  # transformer encoder needs no cuDNN; avoids its host commit
    out = sys.stdout
    sys.stdout = sys.stderr  # library chatter never reaches the protocol stream
    started = perf_counter()
    path, model, tok, _ = load(torch)
    gc.collect(); torch.cuda.empty_cache()

    def predict(question, texts):
        # Mirror cpu_worker.predict_rerank_scores: length-grouped batches of 4, original order restored;
        # CrossEncoder applies a sigmoid to the single logit.
        order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
        scores = [0.0] * len(texts)
        with torch.inference_mode():
            for start in range(0, len(order), 4):
                idx = order[start:start + 4]
                batch = tok([question] * len(idx), [texts[i] for i in idx], padding=True, truncation=True,
                            max_length=1024, return_tensors="pt").to("cuda")
                values = torch.sigmoid(model(**batch).logits.view(-1).float()).tolist()
                for i, v in zip(idx, values):
                    scores[i] = v
        return scores

    predict("warm", ["up"])
    torch.cuda.synchronize()
    import psutil
    ready = dict(ready=True, load_s=round(perf_counter() - started, 3), snapshot=path.name,
                 allocated_mib=round(torch.cuda.memory_allocated() / 2**20, 1),
                 reserved_mib=round(torch.cuda.memory_reserved() / 2**20, 1),
                 host_private_mib=round(psutil.Process().memory_info().private / 2**20))
    out.write(json.dumps(ready) + "\n"); out.flush()
    for line in sys.stdin:
        req = json.loads(line)
        if req.get("op") == "stop":
            break
        question, texts = req["question"], req["texts"]
        torch.cuda.reset_peak_memory_stats()
        t = perf_counter()
        scores = predict(question, texts)
        torch.cuda.synchronize()
        reply = dict(scores=scores, seconds=round(perf_counter() - t, 4), finite=all(map(math.isfinite, scores)),
                     peak_allocated_mib=round(torch.cuda.max_memory_allocated() / 2**20, 1),
                     reserved_mib=round(torch.cuda.memory_reserved() / 2**20, 1))
        out.write(json.dumps(reply) + "\n"); out.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
