"""Summarize qualification traces and independently supplied semantic judgements."""
import argparse
from collections import Counter, defaultdict
from csv import DictReader
from hashlib import sha256
import json
from math import ceil, log2
from pathlib import Path
from statistics import mean


def load(path):
    return json.loads(path.read_bytes())


def load_review(path, rows, benchmark_hash):
    if not path:
        return {}
    if path.suffix.lower() != ".tsv":
        return load(path)
    binding = path.with_name(f"{path.name}.benchmark.sha256")
    if not binding.is_file() or binding.read_text(encoding="ascii").strip() != benchmark_hash:
        raise ValueError("Semantic review is not bound to this benchmark's exact output")
    by_id = {r["id"]: r for r in rows}
    reviewed = {}
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for record in DictReader(handle, delimiter="\t"):
            rid = record["id"]
            row = by_id[rid]
            if rid in reviewed or row["status"] != "COMPLETE":
                raise ValueError(f"Invalid reviewed case: {rid}")
            supported = {int(i) for i in record["supported_links"].split(",") if i}
            citations = row["citations"]
            if not supported <= set(range(1, len(citations) + 1)):
                raise ValueError(f"Invalid citation review: {rid}")
            correct = record["outcome"] in {"correct", "justified_clarification", "justified_abstention"}
            if record["complete"] not in {"yes", "no"}:
                raise ValueError(f"Completeness judgement required: {rid}")
            unsupported = [c["statement"] for i, c in enumerate(citations, 1) if i not in supported]
            observations = row["answer"].get("observations", [])
            reviewed[rid] = dict(outcome=record["outcome"], correct=correct, complete=record["complete"] == "yes",
                                 hallucinated=bool(unsupported), citations=len(citations),
                                 supported_citations=len(supported), unsupported_claims=unsupported,
                                 uncited_observations=observations,
                                 material_claims=len(citations) + len(observations),
                                 supported_material_claims=len(supported),
                                 first_failed_stage=record["earliest_stage"] or None, reason=record["reason"])
    return reviewed


def percentile(values, proportion):
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, ceil(len(ordered) * proportion) - 1)]


def latency(values):
    return dict(n=len(values), p50=percentile(values, .5), p90=percentile(values, .9),
                p95=percentile(values, .95),
                max=max(values, default=None))


def ratio(numerator, denominator):
    return dict(numerator=numerator, denominator=denominator, rate=numerator / denominator if denominator else None)


def frozen_set_result(cases, rows, review):
    expected = {case["id"] for case in cases}
    attempted = {row.get("case_id", row["id"]) for row in rows}
    single_arm = all(row.get("arm", "normal") == "normal" for row in rows) and len(attempted) == len(rows)
    pending = [row["id"] for row in rows if row["status"] == "COMPLETE" and row["id"] not in review]
    strict = None
    if expected and attempted == expected and single_arm and not pending:
        verdicts = [review[row["id"]] for row in rows if row["status"] == "COMPLETE"]
        correct = sum(v["correct"] and v["complete"] and not v["hallucinated"] for v in verdicts)
        strict = ratio(correct, len(expected))
    return {
        "coverage": ratio(len(expected & attempted), len(expected)),
        "missing_case_ids": sorted(expected - attempted),
        "out_of_manifest_case_ids": sorted(attempted - expected),
        "single_arm": single_arm,
        "pending_review_ids": pending,
        "strict_correctness": strict,
    }


def retrieval(row):
    gold = set(map(tuple, row["expected_evidence"]))
    stages = row["trace"]["tracked_passages"]
    rank = next((stage for stage in reversed(stages) if stage["stage"] == "rerank.output"), None)
    if not gold or rank is None:
        return None
    pages = list(dict.fromkeys((hit["source_sha256"], hit["page"]) for hit in rank["hits"]
                               if "source_sha256" in hit and "page" in hit))
    first = next((i for i, page in enumerate(pages, 1) if page in gold), None)
    dcg = sum(1 / log2(i + 2) for i, page in enumerate(pages[:5]) if page in gold)
    ideal = sum(1 / log2(i + 2) for i in range(min(len(gold), 5)))
    return {**{f"recall_at_{k}": len(gold.intersection(pages[:k])) / len(gold) for k in (1, 3, 5, 10)},
            **{f"hit_at_{k}": bool(gold.intersection(pages[:k])) for k in (5, 20)},
            "precision_at_5": len(gold.intersection(pages[:5])) / 5,
            "ndcg_at_5": dcg / ideal,
            "mrr_at_10": 1 / first if first and first <= 10 else 0,
            "reciprocal_rank": 1 / first if first else 0, "first_relevant_rank": first,
            "trace_truncated": bool(rank.get("dropped")), "ranked_unique_pages": len(pages)}


def visual_retrieval(row, gold):
    if not gold:
        return None
    visual = [hit for stage in row["trace"]["tracked_passages"] if stage["stage"] == "channel.visual_text"
              for hit in stage["hits"] if all(k in hit for k in ("source_sha256", "page", "score"))]
    # Raw visual channel, before the per-document cap and image-slot selection.
    visual.sort(key=lambda h: (-h["score"], h["index_id"], h["element_id"]))
    pages = list(dict.fromkeys((hit["source_sha256"], hit["page"]) for hit in visual))
    output_images = {(e["source_sha256"], e["page"]) for e in row.get("evidence", []) if e["kind"] == "visual"}
    first = next((i for i, page in enumerate(pages, 1) if page in gold), None)
    return dict(visual_channel_used=bool(visual), context_visual_recall=len(gold & output_images) / len(gold),
                reciprocal_rank=1 / first if first else 0,
                **{f"recall_at_{k}": len(gold.intersection(pages[:k])) / len(gold) for k in (1, 3, 5)})


def stage_ranks(row):
    gold = set(map(tuple, row["expected_evidence"]))
    if not gold:
        return []
    return [
        {"stage": stage["stage"], "hits": [
            {key: hit[key] for key in ("source_sha256", "page", "element_id", "index_id", "rank") if key in hit}
            for hit in stage["hits"] if (hit.get("source_sha256"), hit.get("page")) in gold],
         "dropped": stage.get("dropped", 0)}
        for stage in row["trace"]["tracked_passages"]
        if stage["stage"].startswith(("channel.", "fusion.", "rerank.", "context."))
    ]


def citation_provenance(row, documents, corpus_version):
    evidence = {e["evidence_id"]: e for e in row.get("evidence", [])}
    verified = [h for trace in row["trace"]["tracked_passages"] if trace["stage"] == "citation.verified"
                for h in trace["hits"]]
    bindings = {tuple(binding) for binding in row.get("binding", [])}
    results = []
    for citation in row.get("citations", []):
        source, page = citation["source_sha256"], citation["page"]
        item = evidence.get(citation["source_id"], {})
        matches = [h for h in verified if h.get("source_sha256") == source and h.get("page") == page
                   and item.get("element_id") and h.get("element_id") == item["element_id"]]
        result = dict(source_id=citation["source_id"], document_sha256=source, page=page,
                      element_id=item.get("element_id"), kind=item.get("kind"),
                      bound_document=source in documents and item.get("source_sha256") == source,
                      physical_page_valid=source in documents and 1 <= page <= documents[source]["pages"]
                      and item.get("page") == page,
                      verified_context_element=bool(matches),
                      bound_version=any(h.get("version") == corpus_version
                                        and (source, h.get("index_id"), h.get("generation_id")) in bindings
                                        for h in matches),
                      quote_present_in_selected_context=(citation["exact_quote"] if item.get("kind")=="text" else None))
        results.append(result)
    return results


def execution_failure(row):
    if row["status"] == "COMPLETE":
        return None
    failures = [stage for stage in row["trace"]["stages"] if stage.get("failure")]
    stage = min(failures, key=lambda item: item["elapsed_ms"], default=None)
    return {"public_error": row.get("error"), "observed_failure": row.get("failure"),
            "shortest_failing_span": stage["operation"] if stage else None,
            "span_failure": stage["failure"] if stage else None}


def summarize(rows, judgements):
    returned = [r for r in rows if r["status"] == "COMPLETE"]
    reviewed = [judgements[r["id"]] for r in returned if r["id"] in judgements]
    scores = [v for r in rows if (v := retrieval(r)) is not None]
    citations = [c for r in returned for c in r["citations"]]
    text_citations = [c for c in citations if c.get("kind", "text")=="text"]
    samples = [s for r in rows for s in r["resource_samples"]]
    profiles = [r["timing"]["exclusive_ms"] for r in rows if r["timing"]]
    observed_stages = sorted(set().union(*profiles))
    pipeline_spans = {"encode": "retrieval.encode", "rerank": "retrieval.rerank",
                      "context": "retrieval.context", "generation": "answer.generate",
                      "verification": "answer.verify"}
    stage_durations = defaultdict(list)
    resource_gpu = []
    for row in rows:
        trace = row["trace"]["stages"]
        for label, operation in pipeline_spans.items():
            runs = [s["elapsed_ms"] for s in trace if s["operation"] == operation]
            if runs:
                stage_durations[label].append(sum(runs) / 1000)
        timings = (row.get("performance") or {}).get("retrieval_seconds") or {}
        if "retrieval_seconds" in timings:
            stage_durations["retrieval_wall"].append(timings["retrieval_seconds"])
        for result in row["resource_samples"]:
            resource_gpu.extend(g["utilization_percent"] for g in result.get("gpus") or []
                                if "utilization_percent" in g)
    tagged = [r for r in rows if r["expected_evidence"]]
    coverage = []
    cited_coverage = []
    for row in tagged:
        if row["status"] == "COMPLETE":
            gold = set(map(tuple, row["expected_evidence"]))
            found = {(e["source_sha256"], e["page"]) for e in row["evidence"]}
            cited = {(c["source_sha256"], c["page"]) for c in row["citations"]}
            coverage.append(len(gold & found) / len(gold))
            if row["expected_decision"] == "answer":
                cited_coverage.append(len(gold & cited) / len(gold))
    rss = [s["ram_bytes"] for s in samples if "ram_bytes" in s]
    vram = [gpu["used_mib"] for s in samples for gpu in s.get("gpus") or []]
    degraded = sum(r["performance"]["candidate_generic_route"] == "degraded" for r in returned)
    timeouts = sum(r.get("failure", {}).get("category") == "timeout" or
                   "TIMEOUT" in (r.get("error") or "") or
                   (r["status"] == "FAILED" and any(d.get("operation") == "reply_timeout"
                                                  for d in r.get("worker_diagnostics", []))) or
                   (r["status"] == "FAILED" and any((s.get("failure") or {}).get("category") == "timeout"
                                                  for s in r["trace"]["stages"]))
                   for r in rows)
    workers = Counter()
    ollama_preloads = [s["elapsed_ms"] / 1000 for r in rows for s in r["trace"]["stages"]
                       if s["operation"] == "ollama.preload" and s["status"] == "ok"]
    ollama_unloads = sum(s["operation"] == "ollama.unload" and s["status"] == "ok"
                         for r in rows for s in r["trace"]["stages"])
    for r in returned:
        for stage, metrics in r["performance"]["cuda_workers"].items():
            for model in metrics.get("cache_misses", []):
                workers[stage, metrics.get("device"), model] += 1
    warm_requests = [
        r for r in returned
        if (q := r["performance"]["cuda_workers"].get("query")) and q.get("worker_reused")
        and not q.get("cache_misses")
        and all(not m.get("cache_misses") for m in r["performance"]["cuda_workers"].values())
        and (r["performance"].get("ollama_preload") or {}).get("reused") is True
        and not any(s["operation"] == "ollama.preload" for s in r["trace"]["stages"])
    ]
    answerable = [r for r in rows if r["expected_decision"] == "answer"]
    cited_links_reviewed = sum(j["citations"] for j in reviewed)
    if any(judgements[r["id"]]["citations"] != len(r["citations"]) for r in returned if r["id"] in judgements):
        raise ValueError("Semantic citation denominators must match output")
    return {
        "requests": len(rows), "completed": len(returned), "semantic_reviewed": len(reviewed),
        "failure_rate": ratio(len(rows) - len(returned), len(rows)),
        "timeout_rate_observed": ratio(timeouts, len(rows)),
        "latency_seconds_all": latency([r["wall_seconds"] for r in rows]),
        "latency_seconds_completed": latency([r["wall_seconds"] for r in returned]),
        "latency_seconds_worker_and_qwen_reuse_observed": latency([r["wall_seconds"] for r in warm_requests]),
        "completed_under_10_seconds": ratio(sum(r["wall_seconds"] < 10 for r in returned), len(rows)),
        "warm_under_10_seconds": ratio(sum(r["wall_seconds"] < 10 for r in warm_requests), len(warm_requests)),
        "latency_seconds_exclusive_by_stage": {stage: latency([p[stage] / 1000 for p in profiles if stage in p])
                                               for stage in observed_stages},
        "latency_seconds_pipeline_spans": {name: latency(values) for name, values in sorted(stage_durations.items())},
        "peak_sampled_host_ram_bytes": max(rss, default=None),
        "peak_sampled_gpu_mib": max(vram, default=None),
        "peak_sampled_gpu_utilization_percent": max(resource_gpu, default=None),
        "degraded_ranking": ratio(degraded, len(returned)),
        "exact_citation_quote_matches": ratio(sum(c["exact_quote"] is True for c in text_citations), len(text_citations)),
        "visual_citation_count": sum(c.get("kind")=="visual" for c in citations),
        "answers_expected_but_without_citations": ratio(sum(not r.get("citations") for r in answerable), len(answerable)),
        "citation_review_coverage": ratio(cited_links_reviewed, len(citations)),
        "context_gold_page_coverage": dict(n=len(coverage), mean=mean(coverage) if coverage else None),
        "citation_gold_page_coverage": dict(n=len(cited_coverage), mean=mean(cited_coverage) if cited_coverage else None),
        "gold_retrieval": dict(eligible=len(tagged), measured=len(scores),
                              **{key: mean(s[key] for s in scores) if scores else None
                                 for key in ("recall_at_1", "recall_at_3", "recall_at_5", "recall_at_10",
                                             "precision_at_5", "ndcg_at_5", "mrr_at_10", "reciprocal_rank",
                                             "hit_at_5", "hit_at_20")}),
        "model_cache_misses": [{"stage": stage, "device": device, "model": model, "count": count,
                                "repeat_misses": count - 1}
                               for (stage, device, model), count in workers.items()],
        "vlm_preload_observed": dict(Counter(str(p["ollama_preload"].get("reused"))
                                          for r in returned if (p := r["performance"]).get("ollama_preload"))),
        "vlm_native_preload_seconds": latency(ollama_preloads),
        "vlm_native_unloads": ollama_unloads,
        "decisions": dict(Counter(r["answer"]["decision"] for r in returned)),
        "clarification_decision": ratio(sum(r["expected_decision"] == "clarify" and
                                            r["answer"]["decision"] == "clarify" for r in returned),
                                        sum(r["expected_decision"] == "clarify" for r in rows)),
        "abstention_decision": ratio(sum(r["expected_decision"] == "abstain" and
                                         r["answer"]["decision"] == "abstain" for r in returned),
                                     sum(r["expected_decision"] == "abstain" for r in rows)),
        "unjustified_non_answer": ratio(sum(r["expected_decision"] == "answer" and
                                            r["answer"]["decision"] in {"clarify", "abstain"} for r in returned),
                                        sum(r["expected_decision"] == "answer" for r in rows)),
        "justified_non_answer_semantically_correct": ratio(
            sum(judgements[r["id"]]["correct"] for r in returned if r["id"] in judgements
                and r["expected_decision"] in {"clarify", "abstain"}),
            sum(r["expected_decision"] in {"clarify", "abstain"} for r in rows)),
        "correctness_review_rate": ratio(sum(j["correct"] for j in reviewed), len(reviewed)),
        "completeness_review_rate": ratio(sum(j["complete"] for j in reviewed), len(reviewed)),
        "correctness_all_attempted": ratio(sum(j["correct"] for j in reviewed), len(rows))
        if len(reviewed) == len(returned) else None,
        "completeness_all_attempted": ratio(sum(j["complete"] for j in reviewed), len(rows))
        if len(reviewed) == len(returned) else None,
        "semantic_outcomes": dict(Counter(j["outcome"] for j in reviewed if "outcome" in j)),
        "hallucination_review_rate": ratio(sum(j["hallucinated"] for j in reviewed), len(reviewed)),
        "first_failed_stage_reviewed": dict(Counter(j["first_failed_stage"] for j in reviewed
                                                    if j.get("first_failed_stage"))),
        "semantic_citation_accuracy": ratio(sum(j["supported_citations"] for j in reviewed),
                                            cited_links_reviewed),
        "semantic_claim_coverage": ratio(sum(j["supported_material_claims"] for j in reviewed
                                            if "material_claims" in j),
                                         sum(j.get("material_claims", 0) for j in reviewed)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--review", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--compare-baseline", type=Path)
    parser.add_argument("--output", type=Path, help="Write metrics to a new file outside any preserved run")
    args = parser.parse_args()
    raw_benchmark = (args.run / "benchmark.json").read_bytes()
    trial = json.loads(raw_benchmark)
    manifest_path = args.manifest or args.run.parent / "manifest-validated.json"
    frozen_manifest = manifest_path.read_bytes()
    if sha256(frozen_manifest).hexdigest() != trial["manifest_sha256"]:
        raise ValueError("Benchmark differs from the selected manifest")
    manifest = json.loads(frozen_manifest)
    rows = trial["rows"]
    review = load_review(args.review, rows, sha256(raw_benchmark).hexdigest())
    if len({r["id"] for r in rows}) != len(rows) or not set(review) <= {r["id"] for r in rows}:
        raise ValueError("Invalid result or review identities")
    categories = defaultdict(list)
    documents = defaultdict(list)
    modalities = defaultdict(list)
    arms = defaultdict(list)
    names = {entry["sha256"]: key for key, entry in manifest["documents"].items()}
    per_citation = {r["id"]: citation_provenance(r, {d["sha256"]: d for d in manifest["documents"].values()},
                                               manifest["corpus_revision"]) for r in rows}
    checks = [c for result in per_citation.values() for c in result]
    visual_truth = {c["id"]: {(manifest["documents"][e["document"]]["sha256"], e["page"])
                              for e in c["evidence"] if e["kind"] == "visual"} for c in manifest["cases"]}
    per_visual = {r["id"]: v for r in rows
                  if (v := visual_retrieval(r, visual_truth.get(r.get("case_id", r["id"])))) is not None}
    for row in rows:
        categories[row["category"]].append(row)
        arms[row.get("arm", "normal")].append(row)
        gold = "document_visual" if visual_truth.get(row.get("case_id", row["id"])) else "document_text_or_no_gold"
        routed = ("upload" if row.get("arm") == "uploaded_photo" else
                  "visual" if row["input"]["visual"] else "text")
        modalities[f"{gold}/{routed}"].append(row)
        keys = {names[digest] for digest, _ in row["expected_evidence"]}
        for key in keys or {"no_ground_truth_document"}:
            documents[key].append(row)
    data = {
        "manifest_sha256": trial["manifest_sha256"],
        "frozen_set": frozen_set_result(manifest["cases"], rows, review),
        "startup": trial["start"],
        "ranking_protocol": "Binary relevance on unique (source SHA-256, physical page); precision denominator 5.",
        "latency_protocol": "Nearest-rank percentiles. Request durations include failed and timed-out cases.",
        "first_request": {"seconds": rows[0]["wall_seconds"], "status": rows[0]["status"]} if rows else None,
        "subsequent_requests": latency([r["wall_seconds"] for r in rows[1:]]),
        "warm_classification": "Subsequent includes modality-triggered cold loads. See per-question model metadata.",
        "total": summarize(rows, review),
        "by_category": {key: summarize(items, review) for key, items in sorted(categories.items())},
        "by_modality": {key: summarize(items, review) for key, items in sorted(modalities.items())},
        "by_arm": {key: summarize(items, review) for key, items in sorted(arms.items())},
        "citation_provenance_checks": {key: ratio(sum(c[key] is True for c in checks), sum(c[key] is not None for c in checks))
                                       for key in ("bound_document", "physical_page_valid",
                                                   "verified_context_element", "bound_version",
                                                   "quote_present_in_selected_context")},
        "by_gold_document": {key: summarize(items, review) for key, items in sorted(documents.items())},
        "visual_channel": dict(eligible=len(per_visual), used=sum(v["visual_channel_used"] for v in per_visual.values()),
                               **{k: mean(v[k] for v in per_visual.values()) if per_visual else None
                                  for k in ("recall_at_1", "recall_at_3", "recall_at_5", "reciprocal_rank",
                                            "context_visual_recall")}),
        "per_question": {r["id"]: {"text_ranking": retrieval(r), "visual_ranking": per_visual.get(r["id"]),
                                   "ranked_gold_by_stage": stage_ranks(r),
                                   "citation_provenance": per_citation[r["id"]],
                                   "execution_failure": execution_failure(r),
                                   "review": review.get(r["id"])} for r in rows},
    }
    output = args.output or args.run / "metrics.json"
    with output.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    if args.compare_baseline:
        baseline = load(args.compare_baseline)
        if baseline["manifest_sha256"] != data["manifest_sha256"]:
            raise ValueError("Comparison requires the same frozen questions")
        fields = ("requests", "completed", "failure_rate", "timeout_rate_observed",
                  "correctness_review_rate", "hallucination_review_rate", "completeness_review_rate",
                  "semantic_citation_accuracy", "citation_gold_page_coverage", "context_gold_page_coverage",
                  "gold_retrieval", "clarification_decision", "abstention_decision",
                  "unjustified_non_answer", "degraded_ranking", "peak_sampled_host_ram_bytes",
                  "peak_sampled_gpu_mib", "latency_seconds_all", "latency_seconds_worker_and_qwen_reuse_observed")
        delta = {}
        for key in fields:
            before, after = baseline["total"].get(key), data["total"].get(key)
            delta[key] = {"baseline": before, "candidate": after}
            if type(before) in (int, float) and type(after) in (int, float):
                delta[key]["change"] = after - before
            elif isinstance(before, dict) and isinstance(after, dict):
                delta[key]["change"] = {k: after[k] - before[k] for k in before.keys() & after.keys()
                                        if type(before[k]) in (int, float) and type(after[k]) in (int, float)}
        comparison = {"manifest_sha256": data["manifest_sha256"], "overall": delta,
                      "visual_channel": {"baseline": baseline["visual_channel"], "candidate": data["visual_channel"]}}
        comparison_path = output.with_name(f"{output.stem}-comparison.json")
        with comparison_path.open("x", encoding="utf-8") as handle:
            handle.write(json.dumps(comparison, ensure_ascii=False, indent=2) + "\n")
    summary = {k: data["total"][k] for k in ("requests", "completed", "latency_seconds_all",
                                           "peak_sampled_host_ram_bytes", "peak_sampled_gpu_mib",
                                           "gold_retrieval")}
    print(json.dumps({**summary, "frozen_set": data["frozen_set"]}, indent=2))


if __name__ == "__main__":
    main()
