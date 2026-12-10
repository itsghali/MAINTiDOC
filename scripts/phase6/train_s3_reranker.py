"""Adapt the reranker on Honeywell and select checkpoints on Searchline rankings."""

import argparse
from collections import defaultdict
from datetime import datetime, timezone
from importlib.metadata import version
import json
import math
import random
from time import perf_counter

from maintidoc.retrieval_evaluation import evaluate
from s3_data import BASELINE, DATASET, OUTPUT, candidate_pools, digest, frozen_inputs, load_split, mrr_at_10, require
from s3_model import (CHECKPOINT_ROOT, MODEL_REVISION, MODEL_ROOT, MODEL_SHA256, configure, load_base,
                      logits, score_rows, scoring_rows, state_digest)


def write_json(path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write("\n")


def mine(rows, cases, corpus, model, tokenizer, config, device):
    pools = {case["id"]: sorted(case["outputs"]["relevance"]) for case in cases}
    scores = score_rows(model, tokenizer, scoring_rows(cases, corpus, pools), config["max_length"], 4, device)
    by_question = {case["inputs"]["question"]: scores[case["id"]]["scores"] for case in cases}
    groups = defaultdict(list)
    for row in rows:
        values = by_question[row["question"]]
        margin = values[row["positive_id"]] - values[row["negative_id"]]
        groups[row["question"]].append((margin, row["id"], row))

    selected = []
    for candidates in groups.values():
        for margin, _, row in sorted(candidates)[:config["negatives_per_question"]]:
            selected.append({"id": row["id"], "question": row["question"], "positive": corpus[row["positive_id"]],
                             "negative": corpus[row["negative_id"]], "base_margin": margin})
    return sorted(selected, key=lambda row: (row["base_margin"], row["id"]))


def train_epoch(model, tokenizer, rows, optimizer, parameters, config, device):
    import torch

    # Use deterministic encoder and head logits while keeping gradient tracking enabled.
    model.eval()
    pair_batch = config["batch_pairs"]
    group_size = pair_batch * config["gradient_accumulation"]
    loss_total, gradient_norms = 0.0, []
    for start in range(0, len(rows), group_size):
        group = rows[start:start + group_size]
        optimizer.zero_grad(set_to_none=True)
        for offset in range(0, len(group), pair_batch):
            batch = group[offset:offset + pair_batch]
            questions = [row["question"] for row in batch]
            scores = logits(model, tokenizer, questions + questions,
                            [row["positive"] for row in batch] + [row["negative"] for row in batch],
                            config["max_length"], device)
            pos, neg = scores.chunk(2)
            loss = torch.nn.functional.softplus(neg - pos).sum()
            require(torch.isfinite(loss).item(), "Non-finite training loss")
            (loss / len(group)).backward()
            loss_total += loss.item()
        norm = torch.nn.utils.clip_grad_norm_(list(parameters.values()), 1.0, error_if_nonfinite=True)
        gradient_norms.append(norm.item())
        optimizer.step()
    require(any(gradient_norms), "All gradients were zero")
    return loss_total / len(rows), gradient_norms


def sanity_scores(model, tokenizer, rows, config, device):
    inputs = [{"id": row["id"], "question": row["question"], "ids": ["positive", "negative"],
               "texts": [row["positive"], row["negative"]]} for row in rows]
    return score_rows(model, tokenizer, inputs, config["max_length"], config["batch_pairs"], device)


def unique_questions(rows, limit):
    selected = {}
    for row in rows:
        selected.setdefault(row["question"], row)
        if len(selected) == limit:
            break
    return list(selected.values())


def run(config, manifest, archived, training, validation, device):
    import torch

    raw_rows, train_cases, train_corpus = training
    _, validation_cases, validation_corpus = validation
    pools = candidate_pools(validation_cases, archived["partitions"]["validation"])
    validation_rows = scoring_rows(validation_cases, validation_corpus, pools)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output = OUTPUT / f"corrective-{config['mode']}-{stamp}"
    output.mkdir(exist_ok=False)
    write_json(output / "config.json", config)
    print(f"[P6-S3] Starting {config['mode']} at {output}", flush=True)
    started = perf_counter()
    try:
        torch.manual_seed(config["seed"])
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
        model, tokenizer = load_base(device)
        mined = mine(raw_rows, train_cases, train_corpus, model, tokenizer, config, device)
        if config["mode"] == "sanity":
            mined = unique_questions(mined, 8)
            before = sanity_scores(model, tokenizer, mined, config, device)
        write_json(output / "mining.json", {"source": "honeywell_rev_a", "candidate_pairs": len(raw_rows),
                   "selection": [{"id": row["id"], "base_margin": row["base_margin"]} for row in mined]})

        parameters, targets = configure(model, config["lora_rank"])
        initial = {name: tensor.detach().cpu().clone() for name, tensor in parameters.items()}
        initial_digest = state_digest(initial)
        optimizer = torch.optim.AdamW(list(parameters.values()), lr=config["learning_rate"], weight_decay=0.01)
        history = []
        best = None
        best_key = ()
        for epoch in range(1, config["epochs"] + 1):
            shuffled = list(mined)
            random.Random(config["seed"] + epoch).shuffle(shuffled)
            loss, norms = train_epoch(model, tokenizer, shuffled, optimizer, parameters, config, device)
            record = {"epoch": epoch, "train_loss": loss, "train_pairs": len(mined), "gradient_norms": norms,
                      "peak_allocated_bytes": torch.cuda.max_memory_allocated(),
                      "peak_reserved_bytes": torch.cuda.max_memory_reserved()}
            if config["mode"] != "sanity":
                predictions = score_rows(model, tokenizer, validation_rows, config["max_length"], 4, device)
                record["validation"] = evaluate(validation_cases, predictions)["global_metrics"]
                metrics = record["validation"]["metrics"]
                metrics["mrr10"] = mrr_at_10(validation_cases, predictions)
                key = (metrics["ndcg5"], metrics["recall5"], metrics["mrr10"])
                if key > best_key:
                    best_key = key
                    state = {name: tensor.detach().cpu().clone() for name, tensor in parameters.items()}
                    changes = {name: (state[name] - original).abs().max().item() for name, original in initial.items()}
                    require(any(value > 0 for value in changes.values()), "Training did not change adaptation parameters")
                    require(not targets or any(value > 0 for name, value in changes.items() if name.endswith(".lora_b")),
                            "Encoder adaptation has zero effect")
                    checkpoint_root = CHECKPOINT_ROOT / output.name
                    checkpoint_root.mkdir(parents=True, exist_ok=True)
                    checkpoint = checkpoint_root / f"epoch-{epoch}.pt"
                    with checkpoint.open("xb") as stream:
                        torch.save({"epoch": epoch, "adaptation_state": state, "lora_rank": config["lora_rank"], "targets": targets,
                                    "base_revision": MODEL_REVISION, "base_weights_sha256": MODEL_SHA256}, stream)
                    best = {"epoch": epoch, "checkpoint": str(checkpoint), "checkpoint_sha256": digest(checkpoint),
                            "state_sha256": state_digest(state), "parameter_max_abs_delta": changes,
                            "validation": record["validation"]}
            history.append(record)
            with (output / "training.jsonl").open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(record, allow_nan=False) + "\n")
            print(f"[P6-S3] Epoch {epoch}/{config['epochs']}, training loss {loss:.6f}", flush=True)

        sanity = None
        if config["mode"] == "sanity":
            after = sanity_scores(model, tokenizer, mined, config, device)
            def margin_loss(predictions):
                gaps = [row["scores"]["negative"] - row["scores"]["positive"] for row in predictions.values()]
                return sum(max(gap, 0) + math.log1p(math.exp(-abs(gap))) for gap in gaps) / len(gaps)

            sanity = {"before": before, "after": after, "loss_before": margin_loss(before),
                      "loss_after": margin_loss(after), "changed_rankings": sum(
                          before[uid]["ranking"] != after[uid]["ranking"] for uid in before),
                      "changed_scores": sum(before[uid]["scores"] != after[uid]["scores"] for uid in before),
                      "state_after": state_digest(parameters)}
            write_json(output / "sanity.json", sanity)
            require(sanity["loss_after"] < sanity["loss_before"] and sanity["changed_scores"] > 0
                    and sanity["state_after"] != initial_digest, "Honeywell overfit sanity check failed")
            require(any(not torch.equal(parameters[name].detach().cpu(), tensor) for name, tensor in initial.items()
                        if name.endswith(".lora_b")), "Overfit check did not change an active encoder adapter")

        summary = {"status": "COMPLETE", "sprint": "P6-S3", "config": config, "best": best, "history": history,
                   "trainable_scope": "encoder_lora_and_scoring_head" if targets else "scoring_head",
                   "trainable_parameters": sum(tensor.numel() for tensor in parameters.values()), "targets": targets,
                   "initial_state_sha256": initial_digest, "runtime_versions": {key: version(key) for key in ("torch", "transformers")},
                   "model_revision": MODEL_REVISION, "model_weights_sha256": MODEL_SHA256,
                   "manifest_sha256": digest(DATASET / "manifest.json"), "baseline_sha256": digest(BASELINE),
                   "training_source": manifest["sources"]["honeywell_rev_a"]["sha256"],
                   "selection_source": "searchline_fr", "excluded_sources_from_training": ["searchline_fr", "series_3000"],
                   "series_3000_accessed": False, "loss": "pairwise softplus(negative_score - positive_score)",
                   "device": torch.cuda.get_device_name(), "seconds": perf_counter() - started}
        write_json(output / "summary.json", summary)
    except Exception as error:
        write_json(output / "failure.json", {"status": "FAILED", "type": type(error).__name__, "detail": str(error)})
        raise
    print(f"[P6-S3] {output / 'summary.json'}", flush=True)
    return output / "summary.json", summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("sanity", "head", "lora", "sweep"), default="sanity")
    parser.add_argument("--epochs", type=int, choices=range(1, 11), default=3)
    parser.add_argument("--batch-pairs", type=int, choices=(1, 2, 4), default=2)
    parser.add_argument("--gradient-accumulation", type=int, choices=range(1, 9), default=4)
    parser.add_argument("--max-length", type=int, choices=(256, 512), default=512)
    parser.add_argument("--lora-rank", type=int, choices=(4, 8), default=4)
    parser.add_argument("--learning-rate", type=float, default=1e-4)
    parser.add_argument("--negatives-per-question", type=int, choices=(1, 2, 3), default=2)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    require(math.isfinite(args.learning_rate) and args.learning_rate > 0, "Invalid learning rate")
    from filelock import FileLock
    from maintidoc.security.outbound import helper_offline
    import torch

    helper_offline()
    manifest, archived = frozen_inputs()
    training, validation = (load_split(manifest, split) for split in ("train", "validation"))
    root = MODEL_ROOT.resolve(strict=True)
    require(torch.cuda.is_available(), "CUDA is required for P6-S3 adaptation")
    device = torch.device("cuda")
    config = vars(args) | {"precision": "fp32", "optimizer": "AdamW"}
    with FileLock(str(root / "locks/maintidoc-gpu.lock"), timeout=60):
        if args.mode != "sweep":
            run(config | {"lora_rank": 0 if args.mode == "head" else args.lora_rank},
                manifest, archived, training, validation, device)
            return
        run(config | {"mode": "sanity", "epochs": 4}, manifest, archived, training, validation, device)
        trials = [run(config | {"mode": "lora", "lora_rank": rank, "learning_rate": rate},
                      manifest, archived, training, validation, device)
                  for rank, rate in ((4, 1e-4), (8, 5e-5))]

    def selection_key(trial):
        metrics = trial[1]["best"]["validation"]["metrics"]
        return metrics["ndcg5"], metrics["recall5"], metrics["mrr10"]

    selected = max(trials, key=selection_key)
    report = {"selection_source": "searchline_fr", "trials": {str(path): selection_key((path, summary))
              for path, summary in trials}, "selected_training_summary": str(selected[0])}
    write_json(selected[0].parent / "sweep.json", report)
    print(f"[P6-S3] Selected training summary: {selected[0]}", flush=True)


if __name__ == "__main__":
    main()
