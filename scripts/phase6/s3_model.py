"""Load the pinned reranker and apply only the explicitly allowed adaptation tensors."""

import hashlib
import math
from pathlib import Path
from time import perf_counter

from run_s2_reranker_pilot import MODEL_PATH, MODEL_REVISION, MODEL_ROOT, MODEL_SHA256, verify_weights
from s3_data import digest, require


CHECKPOINT_ROOT = MODEL_ROOT / "maintidoc/p6-s3"
HEAD_SIZE = 1_050_625
LORA_LAYERS = 2


def load_base(device):
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    model_path = MODEL_PATH.resolve(strict=True)
    verify_weights()
    tokenizer = AutoTokenizer.from_pretrained(model_path, local_files_only=True)
    model, info = AutoModelForSequenceClassification.from_pretrained(
        model_path, local_files_only=True, use_safetensors=True, output_loading_info=True,
    )
    require(not any(info.get(key) for key in ("missing_keys", "unexpected_keys", "mismatched_keys", "error_msgs")),
            "The frozen reranker did not load exactly")
    require(type(model).__name__ == "XLMRobertaForSequenceClassification"
            and model.config.model_type == "xlm-roberta" and model.config.num_labels == 1
            and model.config.num_hidden_layers == len(model.base_model.encoder.layer) == 24
            and model.config.hidden_size == 1024, "Unexpected frozen reranker architecture")
    model.requires_grad_(False)
    return model.to(device).eval(), tokenizer


def configure(model, rank=0):
    import torch
    from torch import nn

    class LoRALinear(nn.Module):
        def __init__(self, projection):
            super().__init__()
            self.base = projection
            self.lora_a = nn.Parameter(projection.weight.new_empty((rank, projection.in_features)))
            self.lora_b = nn.Parameter(projection.weight.new_zeros((projection.out_features, rank)))
            nn.init.kaiming_uniform_(self.lora_a, a=math.sqrt(5))

        def forward(self, inputs):
            return self.base(inputs) + 2 * nn.functional.linear(nn.functional.linear(inputs, self.lora_a), self.lora_b)

    model.classifier.requires_grad_(True)
    head = {f"classifier.{name}" for name, _ in model.classifier.named_parameters()}
    require(sum(p.numel() for p in model.classifier.parameters()) == HEAD_SIZE, "Unexpected scoring-head size")
    targets = []
    if rank:
        for index, layer in list(enumerate(model.base_model.encoder.layer))[-LORA_LAYERS:]:
            attention = layer.attention.self
            for name in ("query", "value"):
                projection = getattr(attention, name, None)
                require(type(projection) is torch.nn.Linear and projection.in_features == projection.out_features == 1024,
                        f"Unexpected encoder projection at layer {index}/{name}")
                path = f"{model.base_model_prefix}.encoder.layer.{index}.attention.self.{name}"
                require(model.get_submodule(path) is projection, f"Unexpected encoder module path: {path}")
                setattr(attention, name, LoRALinear(projection))
                targets.append(path)
    allowed = head | {f"{target}.lora_{suffix}" for target in targets for suffix in ("a", "b")}
    trainable = {name: parameter for name, parameter in model.named_parameters() if parameter.requires_grad}
    require(trainable.keys() == allowed, "Unexpected trainable parameter scope")
    return trainable, targets


def state_digest(state):
    proof = hashlib.sha256()
    for name, tensor in sorted(state.items()):
        cpu = tensor.detach().cpu().contiguous()
        proof.update(f"{name}:{cpu.dtype}:{tuple(cpu.shape)}\n".encode())
        proof.update(cpu.numpy().tobytes())
    return proof.hexdigest()


def load_adaptation(model, checkpoint, expected_epoch, expected_sha=None):
    import torch

    checkpoint = Path(checkpoint).resolve(strict=True)
    require(checkpoint.is_relative_to(CHECKPOINT_ROOT.resolve(strict=True)), "Checkpoint outside P6-S3 model storage")
    checksum = digest(checkpoint)
    if expected_sha is not None:
        require(checksum == expected_sha, "Adaptation checkpoint checksum changed")
    payload = torch.load(checkpoint, weights_only=True, map_location="cpu")
    require(payload["epoch"] == expected_epoch, "Checkpoint does not match the selected epoch")
    rank = payload.get("lora_rank", 0)
    require(type(rank) is int and rank in (0, 4, 8), "Unexpected checkpoint adapter rank")
    if "adaptation_state" in payload:
        state = payload["adaptation_state"]
        require(payload.get("base_revision") == MODEL_REVISION and payload.get("base_weights_sha256") == MODEL_SHA256,
                "Adaptation checkpoint is bound to another base model")
    else:
        state = payload["head_state"]
        require(rank == 0, "Legacy head checkpoint must have rank zero")
    parameters, targets = configure(model, rank)
    require(parameters.keys() == state.keys(), "Checkpoint must contain exactly the expected adaptation tensors")
    if "adaptation_state" in payload:
        require(payload["targets"] == targets, "Checkpoint targets differ from the loaded model")
    before = state_digest(parameters)
    changed = []
    with torch.no_grad():
        for name, parameter in parameters.items():
            tensor = state[name]
            require(tensor.shape == parameter.shape and tensor.dtype == parameter.dtype
                    and torch.isfinite(tensor).all().item(), f"Invalid adaptation tensor: {name}")
            if not torch.equal(parameter.detach().cpu(), tensor):
                changed.append(name)
            parameter.copy_(tensor)
    after = state_digest(parameters)
    require(changed and after == state_digest(state), "Checkpoint is a no-op or did not load exactly")
    if rank:
        require(any(name.endswith(".lora_b") for name in changed), "Checkpoint has no active encoder adaptation")
    model.requires_grad_(False).eval()
    return {"checkpoint_sha256": checksum, "epoch": expected_epoch, "state_before": before, "state_after": after,
            "changed_tensors": changed, "lora_rank": rank, "targets": targets}


def logits(model, tokenizer, questions, passages, max_length, device):
    batch = tokenizer(questions, passages, padding=True, truncation=True, max_length=max_length,
                      return_tensors="pt").to(device)
    return model(**batch).logits.flatten()


def score_rows(model, tokenizer, rows, max_length, batch_size, device):
    import torch

    predictions = {}
    with torch.inference_mode():
        for row in rows:
            texts = row["texts"]
            started = perf_counter()
            scores = []
            for start in range(0, len(texts), batch_size):
                batch = texts[start:start + batch_size]
                scores.extend(logits(model, tokenizer, [row["question"]] * len(batch), batch,
                                     max_length, device).cpu().tolist())
            require(scores and all(math.isfinite(score) for score in scores), f"Invalid score for {row['id']}")
            scores = dict(zip(row["ids"], scores, strict=True))
            predictions[row["id"]] = {"ranking": sorted(scores, key=lambda uid: (-scores[uid], uid)), "scores": scores,
                                      "latency_ms": 1000 * (perf_counter() - started)}
    return predictions


def scoring_rows(cases, corpus, pools):
    return [{"id": case["id"], "question": case["inputs"]["question"], "ids": pools[case["id"]],
             "texts": [corpus[uid] for uid in pools[case["id"]]]} for case in cases]
