"""Build an isolated, resumable FP32 BGE-M3 vector cache for evaluation."""

import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sqlite3
import struct
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from maintidoc.config import get_runtime_settings
from maintidoc.indexing.model import IndexConfig, vector_hash
from maintidoc.ingestion.model import canonical


def key(text):
    return sha256(text.encode("utf-8")).hexdigest()


def insert_embeddings(connection, inputs, encode, *, maximum=8, on_progress=lambda *_: None):
    """Persist completed batches. A failed batch leaves prior work reusable."""
    if type(maximum) is not int or not 1 <= maximum <= 8:
        raise ValueError("Invalid batch size")
    if any(not text or key(text) != digest for digest, text in inputs.items()):
        raise ValueError("Invalid embedding inputs")
    connection.execute("CREATE TABLE IF NOT EXISTS vectors (id TEXT PRIMARY KEY, vector BLOB, checksum TEXT)")
    cached = set()
    for digest, vector, checksum in connection.execute("SELECT id, vector, checksum FROM vectors"):
        if sha256(vector).hexdigest() != checksum:
            raise ValueError("Cached vector checksum mismatch")
        values = struct.unpack("<1024f", vector)
        vector_hash(list(values), 1024)
        cached.add(digest)
    pending = sorted((digest for digest in inputs if digest not in cached),
                     key=lambda digest: (-len(inputs[digest]), digest))
    completed = len(inputs) - len(pending)
    on_progress(completed, len(inputs))
    offset = 0
    while offset < len(pending):
        longest_chars = len(inputs[pending[offset]])
        length_budget = max(1, 8192 // max(1, longest_chars))
        batch = pending[offset:offset + min(maximum, length_budget)]
        values = encode([inputs[digest] for digest in batch])
        if len(values) != len(batch):
            raise ValueError("Embedding count mismatch")
        rows = []
        for digest, vector in zip(batch, values, strict=True):
            checksum = vector_hash(vector, 1024)
            rows.append((digest, struct.pack("<1024f", *vector), checksum))
        with connection:
            connection.executemany("INSERT INTO vectors VALUES (?, ?, ?)", rows)
        offset += len(batch)
        completed += len(batch)
        on_progress(completed, len(inputs))


def mapping_inputs(path):
    mapping = path / "corpus.jsonl"
    raw = mapping.read_bytes()
    meta = json.loads((path / "summary.json").read_bytes())
    if meta["corpus_sha256"] != sha256(raw).hexdigest():
        raise ValueError("Corpus checksum changed")
    inputs, chunks = {}, {}
    for line in raw.splitlines():
        row = json.loads(line)
        digest = key(row["context"])
        if row["id"] in chunks:
            raise ValueError("Duplicate chunk ID")
        inputs[digest] = row["context"]
        chunks[row["id"]] = digest
    return inputs, chunks, meta["corpus_sha256"]


def bind_profile(connection, profile):
    identity = canonical(profile)
    connection.execute("CREATE TABLE IF NOT EXISTS profile (id INTEGER PRIMARY KEY, value TEXT)")
    current = connection.execute("SELECT value FROM profile WHERE id=1").fetchone()
    if current and current[0] != identity:
        raise ValueError("Cache profile changed. Use a separate candidate cache.")
    with connection:
        connection.execute("INSERT OR IGNORE INTO profile VALUES (1, ?)", (identity,))


def comparison_inputs(mapping, inputs, chunks, count):
    """Sample indexed lengths plus fixed source-reviewed positives and queries."""
    from s4_recovery_evidence import verified_mapping

    corpus, questions = verified_mapping(mapping.parent)
    if set(corpus) != chunks.keys():
        raise ValueError('Comparison inputs differ from the frozen corpus')
    selected_questions = []
    for split in ('train', 'validation', 'test'):
        for kind in ('general', 'catalogue'):
            members = sorted(row['id'] for row in questions.values()
                             if row['split'] == split and row['question_type'] == kind)
            selected_questions.extend(members[:2])
    selected = {}
    targets = {}
    ordered = sorted(inputs, key=lambda identity: (len(inputs[identity]), identity))
    for step in range(count):
        identity = ordered[step * (len(ordered) - 1) // max(1, count - 1)]
        selected[identity] = inputs[identity]
    passage_ids = set(selected)
    for qid in selected_questions:
        row = questions[qid]
        question_id = key(row['question'])
        selected[question_id] = row['question']
        targets[qid] = {'vector': question_id, 'positive_vectors': sorted({chunks[cid] for cid in row['positive_ids']})}
        for target in targets[qid]['positive_vectors']:
            selected[target] = inputs[target]
            passage_ids.add(target)
    return selected, {cid: identity for cid, identity in chunks.items() if identity in passage_ids}, targets


def measure_batch(model, torch, batch, device):
    """Measure a single component breakdown alongside the public encode API."""
    from sentence_transformers.util import batch_to_device

    def synchronize():
        if device == 'cuda':
            torch.cuda.synchronize()

    with torch.inference_mode():
        started = perf_counter()
        features = model.tokenize(batch)
        tokenized = perf_counter()
        features = batch_to_device(features, model.device)
        synchronize()
        transferred = perf_counter()
        embeddings = model(features)['sentence_embedding']
        embeddings = torch.nn.functional.normalize(embeddings, p=2, dim=1)
        synchronize()
        computed = perf_counter()
        result = embeddings.cpu().tolist()
        returned = perf_counter()
        reference = model.encode(batch, batch_size=len(batch), normalize_embeddings=True,
                                 show_progress_bar=False).tolist()
    parity = max(abs(left - right) for a, b in zip(result, reference, strict=True)
                 for left, right in zip(a, b, strict=True))
    return dict(batch_size=len(batch), tokenization_seconds=tokenized-started, h2d_seconds=transferred-tokenized,
                forward_normalize_seconds=computed-transferred, d2h_seconds=returned-computed,
                diagnostic_max_abs_difference=parity, comparable_to_encode=parity <= 1e-5)


def component_samples(model, torch, inputs, device):
    try:
        return [measure_batch(model, torch, inputs[:size], device) for size in (1, 4, 8)]
    except (AttributeError, ImportError, KeyError, TypeError):
        # The public encode API remains the comparison path when the installed
        # adapter does not expose compatible component-level instrumentation.
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mapping", type=Path)
    parser.add_argument("cache", type=Path, help="candidate .sqlite3 file outside the active indexes")
    parser.add_argument("--device", choices=("cuda", "cpu"), required=True)
    parser.add_argument("--batch-size", default=8, type=int, choices=range(1, 9))
    parser.add_argument("--sample-count", type=int, choices=range(8, 65),
                        help="Run the bounded historical CPU/CUDA comparison instead of encoding the entire corpus")
    args = parser.parse_args()
    inputs, chunks, corpus_sha = mapping_inputs(args.mapping)
    targets = None
    if args.sample_count:
        inputs, chunks, targets = comparison_inputs(args.mapping, inputs, chunks, args.sample_count)
    normal_parent = (ROOT / "data/phase6/s4").resolve()
    cache = args.cache.resolve()
    if cache.parent != normal_parent or not cache.name.startswith("rt08-cache-") or cache.suffix != ".sqlite3":
        parser.error("Choose a cache named rt08-cache-*.sqlite3 in data/phase6/s4")
    print(f"Verified mapping: {len(chunks)} chunks, {len(inputs)} distinct representations", flush=True)
    from contextlib import nullcontext
    from filelock import FileLock
    from maintidoc.assistant.runtime_manifest import verified_runtime_models
    from maintidoc.indexing.worker import configure_indexing_environment
    from maintidoc.security.outbound import helper_offline
    import os

    config = IndexConfig()
    configure_indexing_environment(config.__dict__)
    helper_offline()
    if args.device == "cpu":
        os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
    wanted = dict(config.runtime_versions)
    if {name: version(name) for name in wanted} != wanted:
        raise ValueError("Run in the verified MAINTiDOC ML runtime")
    if targets is None:
        expected = config.manifest()["models"]
    else:
        from s4_recovery_evidence import archived_index_models

        expected = archived_index_models(normal_parent)
    models, _ = verified_runtime_models(config, expected)
    known = json.loads((ROOT / "data/phase6/s2/dataset-v2-baseline-cuda-20261203T110848553134Z.json").read_bytes())
    if models["bge"]["files"]["model.safetensors"] != known["models"]["embedding"]["sha256"]:
        raise ValueError("BGE-M3 differs from the archived model")
    lock = get_runtime_settings().model_path("locks", "maintidoc-gpu.lock")
    guard = FileLock(str(lock), timeout=60) if args.device == "cuda" else nullcontext()
    with guard, closing(sqlite3.connect(cache)) as connection:
        import_started = perf_counter()
        import torch
        from sentence_transformers import SentenceTransformer
        import_seconds = perf_counter() - import_started
        if args.device == 'cpu':
            from maintidoc.config import get_cpu_settings
            cpu = get_cpu_settings()
            torch.set_num_threads(cpu.threads)
            torch.set_num_interop_threads(cpu.interop_threads)

        if args.device == "cuda":
            if not torch.cuda.is_available():
                raise RuntimeError("CUDA unavailable")
            free, _ = torch.cuda.mem_get_info()
            if free < 4 * 1024**3:
                raise RuntimeError("Insufficient unallocated VRAM for candidate indexing")
            torch.cuda.reset_peak_memory_stats()
        profile = dict(model=models["bge"], device=args.device, precision="float32",
                       max_tokens=config.max_text_tokens, normalized=True, versions=wanted,
                       script_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
        if targets is not None:
            profile.update(sample_count=args.sample_count, sample_sha256=key(canonical(sorted(inputs))))
        bind_profile(connection, profile)
        init = perf_counter()
        model = SentenceTransformer(config.bge_path, device=args.device,
                                    local_files_only=True, model_kwargs={"use_safetensors": True})
        model.eval()
        model.max_seq_length = config.max_text_tokens
        if any(p.dtype != torch.float32 or p.device.type != args.device for p in model.parameters()):
            raise RuntimeError("Model precision or placement mismatch")
        started = perf_counter()
        print(f"Loaded {args.device} FP32 in {started - init:.2f}s", flush=True)
        batches = Counter()
        neural_seconds = 0.0

        def encode(batch):
            nonlocal neural_seconds
            before = perf_counter()
            try:
                with torch.inference_mode():
                    result = model.encode(batch, batch_size=len(batch), normalize_embeddings=True,
                                          show_progress_bar=False)
                if result.dtype.name != "float32" or result.shape != (len(batch), 1024):
                    raise RuntimeError("Unexpected embedding precision")
                batches[len(batch)] += 1
                neural_seconds += perf_counter() - before
                return result.tolist()
            except torch.cuda.OutOfMemoryError:
                if args.device != "cuda" or len(batch) < 2:
                    raise
            torch.cuda.empty_cache()
            middle = len(batch) // 2
            return encode(batch[:middle]) + encode(batch[middle:])

        last = [None]

        def progress(done, total):
            if last[0] is None:
                last[0] = done
            elapsed = perf_counter() - started
            rate = (done - last[0]) / max(elapsed, .001)
            eta = (total - done) / rate if rate else None
            if done == total or done == last[0] or done // 100 != progress.bucket:
                print(f"{done}/{total} elapsed={elapsed:.1f}s rate={rate:.2f}/s ETA={eta}", flush=True)
                progress.bucket = done // 100

        progress.bucket = 0
        insert_embeddings(connection, inputs, encode, maximum=args.batch_size, on_progress=progress)
        measured = dict(import_seconds=import_seconds, encode_seconds=neural_seconds, batches=batches)
        if targets is not None:
            retry_calls = []
            retry_started = perf_counter()
            insert_embeddings(connection, inputs, lambda batch: retry_calls.append(batch) or [],
                              maximum=args.batch_size)
            measured.update(cache_replay_seconds=perf_counter() - retry_started, resumed_without_encoding=not retry_calls,
                            component_samples=component_samples(model, torch, list(inputs.values()), args.device),
                            query_targets=targets, passage_vectors=sorted(set(chunks.values())))
        verified_runtime_models(config, expected)
        connection.execute("CREATE TABLE IF NOT EXISTS chunks (corpus TEXT, id TEXT, vector_id TEXT,"
                           " PRIMARY KEY (corpus, id))")
        with connection:
            connection.executemany("INSERT OR IGNORE INTO chunks VALUES (?, ?, ?)",
                                   ((corpus_sha, cid, vector_id) for cid, vector_id in chunks.items()))
        print(json.dumps(dict(status="COMPLETE", chunks=len(chunks), unique=len(inputs),
                              encoded=len(inputs)-last[0], load_s=started-init, elapsed_s=perf_counter()-started,
                              peak_vram_bytes=torch.cuda.max_memory_allocated() if args.device == "cuda" else 0,
                              **measured)),
              flush=True)


if __name__ == "__main__":
    main()
