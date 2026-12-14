"""P6-S4 isolated retrieval replay on the RT08 source map. No index writes.

Each S2 question has one judged location. Representations of that same
location count once. The location may be inside a long parent, so separately
measure whether a literal answer anchor survives packing of source text.
"""

import argparse
from collections import Counter, defaultdict
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from hashlib import sha256
import json
from math import ceil, log2
from pathlib import Path
import re
import sqlite3
from statistics import mean, median
import sys
from time import perf_counter
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/phase6"
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from maintidoc.assistant.context_packing import pack_texts
import rt08_v2 as v2
from run_s2_lexical_pilot import fts_query


def historical():
    """Replay only already-frozen P6-S2 outputs, never merge with wider scores."""
    path = DATA / "s2/dataset-v2-baseline-cuda-20261203T110848553134Z.json"
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != "e79a946528905ad6122c31699128d87cd11df8a902a1412f2caea350148cb536":
        raise ValueError("S2 archive changed")
    archive = json.loads(raw)
    rows = []
    for split, part in archive["partitions"].items():
        for q in part["questions"]:
            targets = [k for k, grade in q["outputs"]["relevance"].items() if grade > 0]
            if len(targets) != 1:
                raise ValueError("Expected one S2 location")
            for name, predictions in part["predictions"].items():
                prediction = predictions[q["id"]]
                rows.append(dict(method=name, split=split, question_type=q["metadata"]["category"],
                                 rank=first(prediction["ranking"], targets), mapped=True,
                                 latency_ms=prediction["latency_ms"]))
    return archive, summarize(rows, 10)


def first(ids, positives):
    return next((i for i, cid in enumerate(ids, 1) if cid in positives), 0)


def metrics(rows, depth):
    """Unmapped questions score zero in coverage-aware metrics."""
    ranks = [r["rank"] for r in rows]
    result = {"n": len(rows)}
    if ranks:
        for k in (1, 3, 5, 10, 20):
            if k <= depth:
                result[f"hit@{k}"] = result[f"recall@{k}"] = mean(0 < rank <= k for rank in ranks)
                result[f"ndcg@{k}"] = mean(1 / log2(1 + rank) if 0 < rank <= k else 0 for rank in ranks)
        result[f"mrr@{depth}"] = mean(1 / rank if 0 < rank <= depth else 0 for rank in ranks)
    return result


def distribution(values):
    values = sorted(values)
    if not values:
        return {"n": 0}
    return dict(n=len(values), median=median(values),
                p95=values[ceil(.95 * len(values)) - 1], maximum=values[-1])


def summarize(rows, depth):
    groups = defaultdict(list)
    for r in rows:
        for group in ("all", r["split"], r["question_type"]):
            groups[group, r["method"]].append(r)
    report = defaultdict(dict)
    for (group, name), items in groups.items():
        report[group][name] = dict(
            full=metrics(items, depth),
            mapped=metrics([r for r in items if r["mapped"]], depth),
            latency_ms=distribution(r["latency_ms"] for r in items))
    return dict(report)


def lexical(connection, table, corpus, field):
    connection.execute(f"CREATE VIRTUAL TABLE {table} USING fts5(id UNINDEXED, body)")
    connection.executemany(f"INSERT INTO {table} VALUES(?,?)",
                           ((cid, record[field]) for cid, record in corpus.items()))


def query(connection, table, question):
    terms = fts_query(question)
    if not terms:
        return []
    return [row[0] for row in connection.execute(
        f"SELECT id FROM {table} WHERE {table} MATCH ? ORDER BY rank, id LIMIT 20", (terms,))]


def fuse(*rankings):
    scores = Counter()
    for ranking in rankings:
        for i, cid in enumerate(ranking, 1):
            scores[cid] += 1 / (60 + i)
    return [cid for cid, score in scores.most_common(20)]


def identifiers(question):
    return set(re.findall(r"(?<![\w-])[\w]+(?:-[\w]+)*(?![\w-])", question.casefold()))


def prioritize(ids, exact):
    # An explicit part code is a ranking feature only. Keep competing evidence.
    existing = set(ids)
    leading = [cid for cid in ids if cid in exact]
    leading.extend(sorted(exact - existing))
    return (leading + [cid for cid in ids if cid not in exact])[:20]


def resolve(question, references, equipment, catalogue):
    tokens = identifiers(question)
    known = [key for key in tokens if key in references]
    exact = references[known[0]] if len(known) == 1 else set()
    present = [key for key in equipment if key.casefold() in tokens]
    scope = present[0] if len(present) == 1 else None
    decision = v2.resolve(question, catalogue.keys(), scope, catalogue)
    return exact, decision


def evidence_ids(ids, corpus, policy):
    if policy == "expand":
        expanded = []
        for cid in ids:
            expanded.append(cid)
            parent = corpus[cid].get("parent_id")
            if parent:
                expanded.append(parent)
        return list(dict.fromkeys(expanded))[:5]
    if policy in ("dedup", "adaptive"):
        chosen, parents, seen = [], set(), set()
        for cid in ids:
            row = corpus[cid]
            digest = (row["source_sha256"], v2.normalize(row["text"]))
            parent = row.get("parent_id")
            if cid in parents or parent in chosen or digest in seen:
                continue
            chosen.append(cid)
            parents.add(parent)
            seen.add(digest)
            if len(chosen) == 5:
                break
        return chosen
    return ids[:5]


def pack(ids, corpus, policy):
    records = [(SimpleNamespace(id=cid, payload=corpus[cid]), -i)
               for i, cid in enumerate(evidence_ids(ids, corpus, policy))]
    # 4096 context / one image reserve, same character budget as assistant_service.
    ordered, texts = pack_texts(records, 2592, adaptive=policy == "adaptive")
    return [(record.id, text) for (record, _), text in zip(ordered, texts, strict=True)]


def context_check(ids, corpus, q, policy):
    start = perf_counter()
    packed = pack(ids, corpus, policy)
    ms = (perf_counter() - start) * 1000
    # Only score after selection. A literal anchor is not proof of entailment.
    anchor = v2.normalize(q["answer_anchor"])
    retained = [text for cid, text in packed if cid in q["positive_ids"]]

    def whole(cid, text):
        if cid not in q["positive_ids"]:
            return False
        if corpus[cid]["kind"] == "general":
            return len(text) >= q.get("positive", {}).get("end", len(corpus[cid]["text"]))
        return text == corpus[cid]["text"]

    def contains(text):
        return bool(anchor and " " + anchor + " " in " " + v2.normalize(text) + " ")
    return dict(location=bool(retained), whole_span=any(whole(cid, text) for cid, text in packed),
                anchor=any(map(contains, retained)),
                anchor_eligible=any(contains(corpus[cid]["text"]) for cid in q["positive_ids"]),
                truncated=sum(len(text) < len(corpus[cid]["text"]) for cid, text in packed),
                characters=sum(len(text) for cid, text in packed), latency_ms=ms)


def context_summary(rows):
    result = {}
    for policy in rows[0]:
        values = [r[policy] for r in rows]
        result[policy] = {key: sum(v[key] for v in values)
                          for key in ("location", "whole_span", "anchor", "anchor_eligible", "truncated")}
        result[policy]["mean_characters"] = mean(v["characters"] for v in values)
        result[policy]["latency_ms"] = distribution(v["latency_ms"] for v in values)
    return result


@contextmanager
def cpu_models(archive, output, enabled):
    """Use the existing offline CPU worker, never connect to a production store."""
    if not enabled:
        yield None
        return
    sys.path.insert(0, str(ROOT / "scripts/phase1"))
    import assistant_service as app
    from maintidoc.assistant.runtime_manifest import verified_runtime_models
    from maintidoc.context_index import ContextIndexConfig
    from maintidoc.ingestion.model import Config, canonical, digest
    from maintidoc.security.artifacts import private_execution
    from run_s2_reranker_pilot import MODEL_PATH, verify_weights

    config = ContextIndexConfig()
    models = config.manifest()["models"]
    if (models["bge"]["files"]["model.safetensors"] != archive["models"]["embedding"]["sha256"]
            or Path(app.PATHS["bge"]).resolve() != Path(models["bge"]["path"])
            or Path(app.PATHS["reranker"]).resolve() != MODEL_PATH.resolve()):
        raise ValueError("Model mismatch")
    verify_weights()
    verified_runtime_models(config, models)
    runtime = json.loads((ROOT / "data/phase1/s1/environment.json").read_bytes())
    index = SimpleNamespace(config=config, ingestion=SimpleNamespace(config=Config(**runtime)),
                            _assistant_model_stamp=digest(canonical(models).encode()))
    def call(question, texts=None):
        phase = "query" if texts is None else "rerank"
        params = {} if texts is None else dict(texts=texts)
        return app.worker(index, output, phase, worker_placement="cpu_fp32",
                          question=question, **params)
    try:
        with private_execution():
            yield call
        verified_runtime_models(config, models)
        verify_weights()
    finally:
        app.release_worker()


def dense_index(corpus, call):
    import numpy as np
    from maintidoc.indexing.model import vector_hash

    unique = {}
    for i, item in enumerate(corpus.values(), 1):
        text = item["context"]
        if text not in unique:
            vector = call(text)["text"]
            vector_hash(vector, 1024)
            unique[text] = np.asarray(vector, dtype=np.float32)
        if i % 100 == 0:
            print(f"CPU FP32 indexing {i}/{len(corpus)}", flush=True)
    matrix = np.stack([unique[r["context"]] for r in corpus.values()])
    keys = list(corpus)

    def search(question):
        encoded = call(question)
        vector_hash(encoded["text"], 1024)
        scores = matrix @ np.asarray(encoded["text"], dtype=np.float32)
        return [keys[i] for i in np.argsort(-scores, kind="stable")[:20]]
    return search


def timed(fn, *args):
    start = perf_counter()
    result = fn(*args)
    return result, (perf_counter() - start) * 1000


def rank(question, connection, corpus, lookup, dense, call):
    """No labels, expected answer, annotated family or source hint enters here."""
    methods = {table: timed(query, connection, table, question)
               for table in ("general", "combined", "contextual")}
    (exact, decision), routing_ms = timed(resolve, question, *lookup)
    lexical_ids, lexical_ms = methods["contextual"]
    promoted, promotion_ms = timed(prioritize, lexical_ids, exact)
    methods["reference"] = (promoted, lexical_ms + routing_ms + promotion_ms)
    bypass = decision["decision"] == "BYPASS_CANDIDATE"
    fallback = "reference"
    stages = {"routing": routing_ms}
    if dense:
        dense_ids, dense_ms = methods["dense"] = timed(dense, question)
        fused, fusion_ms = timed(fuse, lexical_ids, dense_ids)
        ids, promote_ms = timed(prioritize, fused, exact)
        elapsed = dense_ms + lexical_ms + routing_ms + fusion_ms + promote_ms
        methods["hybrid"] = ids, elapsed
        texts = [corpus[cid]["context"] for cid in ids]
        result, rerank_ms = timed(call, question, texts)
        stages.update(fusion=fusion_ms, rerank=rerank_ms)
        ordered = [cid for cid, score in sorted(zip(ids, result["scores"], strict=True),
                                                key=lambda pair: -pair[1])]
        methods["reranked"] = ordered, elapsed + rerank_ms
        constrained, reorder_ms = timed(prioritize, ordered, exact)
        methods["constrained"] = constrained, elapsed + rerank_ms + reorder_ms
        fallback = "constrained"
    methods["v2"] = (decision["matches"][:20], routing_ms) if bypass else methods[fallback]
    return methods, decision, stages


def evaluate(corpus, questions, call):
    references = defaultdict(set)
    for cid, row in corpus.items():
        if row.get("reference"):
            references[row["reference"].casefold()].add(cid)
    atomic = {cid: row for cid, row in corpus.items() if row["kind"] == "atomic"}
    catalogue, excluded = v2.parse(atomic)
    equipment = {row["equipment"] for row in catalogue.values() if row["equipment"]}
    lookup = (references, equipment, catalogue)
    dense, build_ms = timed(dense_index, corpus, call) if call else (None, None)
    rows, decisions, contexts = [], [], []
    timing = defaultdict(list)
    with closing(sqlite3.connect(":memory:")) as db:
        lexical(db, "general", {k: v for k, v in corpus.items() if v["kind"] == "general"}, "text")
        lexical(db, "combined", corpus, "text")
        lexical(db, "contextual", corpus, "context")
        for q in questions:
            methods, decision, stages = rank(q["question"], db, corpus, lookup, dense, call)
            for key, ms in stages.items():
                timing[key].append(ms)
            positives = q["positive_ids"]
            for name, (ids, elapsed) in methods.items():
                rows.append(dict(id=q["id"], split=q["split"], question_type=q["question_type"],
                                 method=name, ids=ids, rank=first(ids, positives),
                                 mapped=bool(positives), latency_ms=elapsed))
            decisions.append(dict(id=q["id"], **decision,
                                  matched=bool(first(decision["matches"][:1], positives))))
            ids = methods["v2"][0]
            ctx = {policy: context_check(ids, corpus, q, policy)
                   for policy in ("top5", "expand", "dedup", "adaptive")}
            ctx["general"] = context_check(methods["general"][0], corpus, q, "top5")
            ctx["contextual"] = context_check(methods["contextual"][0], corpus, q, "top5")
            contexts.append(ctx)
    candidates = [r for r in decisions if r["decision"] == "BYPASS_CANDIDATE"]
    incorrect = sum(not r["matched"] for r in candidates)
    summary = dict(
        questions=len(questions), mapped=sum(bool(q["positive_ids"]) for q in questions),
        kinds=Counter(row["kind"] for row in corpus.values()),
        v2=dict(parsed=len(catalogue), atomic=len(atomic), excluded=excluded,
                coverage=len(catalogue) / len(atomic) if atomic else None,
                decisions=Counter(r["decision"] for r in decisions),
                reasons=Counter(r.get("reason", r.get("mode")) for r in decisions),
                bypass_coverage=len(candidates) / len(questions), incorrect=incorrect,
                incorrect_rate=incorrect / len(candidates) if candidates else None),
        dense_index_ms=build_ms, stages_ms={k: distribution(v) for k, v in timing.items()},
        retrieval=summarize(rows, 20), context=context_summary(contexts))
    return summary, rows, decisions, contexts


def validate(corpus, questions, archive):
    expected = Counter((split, row["inputs"]["question"]) for split, part in archive["partitions"].items()
                       for row in part["questions"])
    if (Counter((q["split"], q["question"]) for q in questions) != expected
            or len({q["id"] for q in questions}) != len(questions)):
        raise ValueError("Changed question scope or partition")
    allowed = {s["sha256"] for s in archive["sources"].values()}
    for row in corpus.values():
        if row["source_sha256"] not in allowed:
            raise ValueError("Out-of-scope document")
        parent = row.get("parent_id")
        if parent and any(corpus[parent][k] != row[k] for k in ("source_sha256", "page")):
            raise ValueError("Cross-source parent")
    for q in questions:
        for cid in q["positive_ids"]:
            if any(corpus[cid][k] != q[k] for k in ("source_sha256", "page")):
                raise ValueError("Cross-source judgment")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mapping", type=Path)
    parser.add_argument("--cpu", action="store_true", help="also run verified BGE-M3 and reranker FP32")
    args = parser.parse_args()
    archive, replay = historical()
    paths = [args.mapping / f"{name}.jsonl" for name in ("corpus", "questions")]
    bodies = [p.read_bytes() for p in paths]
    meta = json.loads((args.mapping / "summary.json").read_bytes())
    for p, raw in zip(paths, bodies):
        if sha256(raw).hexdigest() != meta[p.stem + "_sha256"]:
            raise ValueError("Mapping checksum changed")
    records, questions = [[json.loads(line) for line in raw.splitlines()] for raw in bodies]
    corpus = {row["id"]: row for row in records}
    if len(corpus) != len(records):
        raise ValueError("Duplicate corpus IDs")
    validate(corpus, questions, archive)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    out = DATA / "s4" / f"rt08-f64c-{stamp}"
    out.mkdir()
    print(out, flush=True)
    with cpu_models(archive, out, args.cpu) as call:
        summary, rows, decisions, contexts = evaluate(corpus, questions, call)
    summary.update(
        mapping=args.mapping.name, human_review="PENDING", cpu_models=args.cpu,
        inputs={p.name: sha256(raw).hexdigest() for p, raw in zip(paths, bodies)},
        scripts={p.name: sha256(p.read_bytes()).hexdigest() for p in
                 (Path(__file__), Path(v2.__file__), Path(__file__).with_name("run_s2_lexical_pilot.py"))},
        scope="All three S2 manuals pooled. One positive location per question. Unjudged locations score zero.",
        timing="In-memory stages, nearest-rank p95. CPU dense includes query encoding. No DB, UI or LLM.",
        fallback="constrained" if args.cpu else "reference",
        context_scope="2592 characters, 1200 per result. Whole marked span and normalized anchor retention.",
        s2_replay=dict(scope=archive["scope"], latency_scope=archive["latency_scope"],
                       source="dataset-v2-baseline-cuda-20261203T110848553134Z.json", retrieval=replay))
    for name, values in (("rankings", rows), ("decisions", decisions),
                         ("contexts", [dict(id=q["id"], policies=c) for q, c in zip(questions, contexts)])):
        with (out / f"{name}.jsonl").open("x", encoding="utf8") as f:
            for row in values:
                print(json.dumps(row, allow_nan=False), file=f)
    with (out / "summary.json").open("x", encoding="utf8") as f:
        json.dump(summary, f, indent=2, allow_nan=False)
    for name, group in summary["retrieval"]["all"].items():
        print(name, {k: round(x, 4) for k, x in group["full"].items()
                     if k in {"n", "hit@1", "hit@5", "hit@20", "mrr@20"}})


if __name__ == "__main__":
    main()
