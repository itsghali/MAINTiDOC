"""R9 reranker representation bench on frozen cross-encoder inputs (in-memory only).

Compares the production CPU fp32 bge-reranker-v2-m3 with two derived in-memory representations:
dynamic int8 (torch quantize_dynamic on Linear layers, CPU) and fp16 on CUDA. Nothing is written
to the model store. Run with the worker interpreter and the C:/models runtime site-packages:

    $env:PYTHONPATH = "src;C:/models/runtimes/maintidoc-ml-py312/site-packages"; $env:HF_HUB_OFFLINE = "1"
    & "$env:APPDATA/uv/python/cpython-3.12.15-windows-x86_64-none/python.exe" scripts/phase7/recovery/r9_rerank_bench.py
(the runtime wheels are cp312; the project .venv is 3.11)
"""
from __future__ import annotations

import gc
import json
import os
from pathlib import Path
from statistics import median
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "data/phase7/s2/recovery/r9-model-comparison"
SNAPSHOTS = Path("C:/models/huggingface/hub/models--BAAI--bge-reranker-v2-m3/snapshots")
THREADS, BATCH, REPEATS = 4, 4, 3


def predict(model, question, texts):
    # Mirror cpu_worker.predict_rerank_scores: length-grouped batches, original order restored.
    order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
    preds = model.predict([(question, texts[i]) for i in order], batch_size=BATCH, show_progress_bar=False)
    scores = [0.0] * len(texts)
    for slot, i in enumerate(order):
        scores[i] = float(preds[slot])
    return scores


def spearman(a, b):
    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0] * len(v)
        for pos, i in enumerate(order):
            r[i] = pos
        return r
    ra, rb = ranks(a), ranks(b)
    n = len(a)
    if n < 2:
        return 1.0
    d2 = sum((x - y) ** 2 for x, y in zip(ra, rb))
    return 1 - 6 * d2 / (n * (n * n - 1))


def topk(scores, k):
    return set(sorted(range(len(scores)), key=lambda i: -scores[i])[:k])


def rss_mib():
    import psutil
    return round(psutil.Process().memory_info().rss / 2**20, 1)


def gpu_used():
    import subprocess
    out = subprocess.check_output(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], text=True)
    return int(out.split()[0])


def ollama(path, body=None, timeout=300):
    import urllib.request
    req = urllib.request.Request("http://127.0.0.1:11435" + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def qwen_check():
    """Is Qwen still fully GPU-resident, and is a fixed warm chat unchanged, beside the CUDA reranker?"""
    ps = [m for m in ollama("/api/ps")["models"] if m["name"] == "qwen3.5:4b-q8_0"]
    chat = ollama("/api/chat", dict(model="qwen3.5:4b-q8_0", stream=False, think=False, keep_alive="10m",
                                     messages=[dict(role="user", content=f"[{perf_counter()}] Décris un manuel de maintenance en une phrase.")],
                                     options=dict(temperature=0, seed=42, num_ctx=4096, num_predict=64, num_gpu=99)))
    return dict(resident=bool(ps), size_mib=round(ps[0]["size"] / 2**20) if ps else None,
                size_vram_mib=round(ps[0]["size_vram"] / 2**20) if ps else None,
                fully_on_gpu=bool(ps) and ps[0]["size_vram"] >= ps[0]["size"],
                chat_total_s=round(chat["total_duration"] / 1e9, 3), chat_load_s=round(chat["load_duration"] / 1e9, 3),
                eval_tok_s=round(chat["eval_count"] / (chat["eval_duration"] / 1e9), 1), gpu_total_used_mib=gpu_used())


def main() -> int:
    import torch
    from sentence_transformers import CrossEncoder
    torch.set_num_threads(THREADS)
    torch.set_num_interop_threads(1)
    path = next(SNAPSHOTS.iterdir())
    inputs = json.loads((OUT / "rerank-inputs.json").read_text(encoding="utf-8"))["inputs"]
    variants = ["cpu_fp32", "cpu_int8_dynamic"] + (["cuda_fp16"] if torch.cuda.is_available() else [])
    if "--co-resident-qwen" in sys.argv:
        variants = ["cpu_fp32", "cuda_fp16"]
    report = dict(model_path=str(path), threads=THREADS, batch=BATCH, repeats=REPEATS, inputs=len(inputs),
                  pairs=sum(len(i["texts"]) for i in inputs), cuda=torch.cuda.is_available(), variants={})
    reference = None
    if "--co-resident-qwen" in sys.argv:
        report["qwen_before"] = qwen_check()  # preloads Qwen (num_ctx 4096, num_gpu 99) like prepare_qwen
        print("qwen_before", report["qwen_before"], flush=True)
    for variant in variants:
        gc.collect()
        rss0 = rss_mib()
        t0 = perf_counter()
        device = "cuda" if variant == "cuda_fp16" else "cpu"
        model = CrossEncoder(str(path), device=device, local_files_only=True, max_length=1024,
                             model_kwargs={"low_cpu_mem_usage": True})
        if variant == "cpu_int8_dynamic":
            # In place, so every reference held by the sentence-transformers wrapper uses int8 Linear layers.
            torch.ao.quantization.quantize_dynamic(model[0].auto_model, {torch.nn.Linear}, dtype=torch.qint8, inplace=True)
            quantized = sum("quantized" in type(m).__module__ for m in model.modules())
            if not quantized:
                raise SystemExit("int8 quantization not applied")
        if variant == "cuda_fp16":
            torch.cuda.reset_peak_memory_stats()
            model[0].auto_model.half()
            gc.collect(); torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats()
            report.setdefault("cuda_resident_after_half_mib", round(torch.cuda.memory_allocated() / 2**20, 1))
        load_s = round(perf_counter() - t0, 2)
        predict(model, inputs[0]["question"], inputs[0]["texts"][:2])  # warm-up
        per_input, all_scores = [], []
        for item in inputs:
            times = []
            for _ in range(REPEATS):
                t = perf_counter()
                scores = predict(model, item["question"], item["texts"])
                if device == "cuda":
                    torch.cuda.synchronize()
                times.append(perf_counter() - t)
            all_scores.append(scores)
            per_input.append(dict(case=item["case"], pairs=len(item["texts"]), chars=sum(map(len, item["texts"])),
                                  warm_s_median=round(median(times), 3)))
        entry = dict(load_s=load_s, rss_delta_mib=round(rss_mib() - rss0, 1),
                     warm_s_median_per_input=round(median(p["warm_s_median"] for p in per_input), 3),
                     warm_s_total=round(sum(p["warm_s_median"] for p in per_input), 2), per_input=per_input)
        if device == "cuda":
            entry["cuda_peak_allocated_mib"] = round(torch.cuda.max_memory_allocated() / 2**20, 1)
            entry["gpu_total_used_mib_after"] = gpu_used()
            if "--co-resident-qwen" in sys.argv:
                entry["qwen_after"] = qwen_check()
        if reference is None:
            reference = all_scores
        else:
            rho = [spearman(a, b) for a, b in zip(reference, all_scores)]
            top1 = sum(max(range(len(a)), key=a.__getitem__) == max(range(len(b)), key=b.__getitem__)
                       for a, b in zip(reference, all_scores) if a)
            top5 = [len(topk(a, 5) & topk(b, 5)) / min(5, len(a)) for a, b in zip(reference, all_scores) if a]
            maxdiff = max(abs(x - y) for a, b in zip(reference, all_scores) for x, y in zip(a, b))
            entry.update(spearman_median=round(median(rho), 4), spearman_min=round(min(rho), 4),
                         top1_equal=f"{top1}/{len(reference)}", top5_overlap_mean=round(sum(top5) / len(top5), 4),
                         top5_overlap_min=round(min(top5), 4), max_abs_score_diff=round(maxdiff, 4))
        report["variants"][variant] = entry
        print(variant, {k: v for k, v in entry.items() if k != "per_input"}, flush=True)
        del model
        gc.collect()
        if device == "cuda":
            torch.cuda.empty_cache()
    name = "rerank-bench-coresident.json" if "--co-resident-qwen" in sys.argv else "rerank-bench.json"
    (OUT / name).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
