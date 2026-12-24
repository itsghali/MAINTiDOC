"""Read-only R6 comparison on the accepted R5 candidate generations."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from statistics import median
from time import perf_counter
from traceback import extract_tb
from types import SimpleNamespace

import pymupdf

from r5_compare import ROOT, active, live_snapshot, save, stored_reports, verify_stores
from r5_fixtures import CASES
from maintidoc.assistant import corpus
from maintidoc.assistant.candidate_ranking import lexical_tokens
from maintidoc.assistant.request_router import documentary_settings
from maintidoc.assistant.grounding import verify_pdf
from maintidoc.observability import CAPTURE, RequestDiagnostics
from maintidoc.security.artifacts import private_execution


RUN = ROOT / "data/phase7/s2/recovery/r5-verification"
QUALIFICATION = ROOT / "data/phase6/s4/el-v1/qualification-50-v1/manifest.json"
EQUIVALENT_ROWS = {
    "Q02": [(18, ["770018", "exhalation valve"])],
    "Q13": [(18, ["770016", "cartridge connector"])],
}


def exact_matches(items, requirements):
    normalized = []
    for item in items:
        text = item["text"]
        # A co-occurrence across different table rows cannot bind a part or
        # cause to its value. Raw PDF text layer is checked at page level.
        segments = text.splitlines() if item.get("element_type") == "table" else [text]
        normalized.extend((item["page"], " " + " ".join(lexical_tokens(segment)) + " ")
                          for segment in segments)
    return [
        any(page == number and all(" " + " ".join(lexical_tokens(term)) + " " in text for term in terms)
            for number, text in normalized)
        for page, terms in requirements
    ]


def cases():
    # In addition to the previously source-judged R5 cases, freeze individual
    # row/step checks here. The qualification fixture supplies the questions.
    required = {
        "Q02": [(55, ["770018", "Soupape d'exhalation"])],
        "Q13": [(55, ["770016", "Connecteur", "cartouche"])],
        "Q18": [(5, [code, "orange", meaning]) for code, meaning in (
            ("AL-01", "chemin FC degrade"), ("AL-02", "disque en pre-alerte"),
            ("AL-04", "capacite libre faible"))],
        "Q19": [(3, [part]) for part in ("Identifier le serveur et le volume affecte",
                 "Consulter les journaux et l’état des chemins", "des ports FC et des deux switches",
                 "Comparer les WWPN et le zoning", "Ne rien modifier avant validation")],
        "Q27": [(2, [part]) for part in ("numeros de serie", "version du micrologiciel",
                 "autorisations d’acces", "sauvegarde / politique de protection", "identifiant de baie")],
    }
    qualification = json.loads(QUALIFICATION.read_bytes())
    for row in qualification["cases"]:
        if row["id"] in required:
            target = qualification["documents"][row["evidence"][0]["document"]]["sha256"][:8]
            yield row["id"], "history", target, row["question"], required[row["id"]]
    yield from CASES
    yield ("r6-hx-capot", "independent", "hx", "How wide is the HX-816 cover in the parts list?",
           [(2, ["Capot", "HX-816", "30"])])
    yield ("r6-mx-bracket", "development", "mx", "Que faut-il inspecter après avoir isolé le modèle MX-41 ?",
           [(1, ["Inspect the support bracket"])])


class EvidenceCapture(RequestDiagnostics):
    def __init__(self, source_digest, requirements, equivalent):
        super().__init__(all_passages=True)
        self.source_digest = source_digest
        self.requirements = requirements
        self.equivalent = equivalent
        self.coverage = []
        self.fused = []
        self.dense = []

    def track(self, stage, payloads, scores=None):
        rows = list(payloads)
        if stage == "fusion.generic":
            self.fused = rows[:20]
        elif stage == "channel.dense" and scores is not None:
            self.dense.extend(zip(rows, scores, strict=True))
        flags = [exact_matches([row], self.requirements) if row.get("source_sha256") == self.source_digest
                 else [False] * len(self.requirements) for row in rows]
        ranks = [next((n for n, row in enumerate(flags, 1) if row[i]), None)
                 for i in range(len(self.requirements))]
        equivalent = {}
        if self.equivalent:
            alternate = [exact_matches([row], self.equivalent) if row.get("source_sha256") == self.source_digest
                         else [False] * len(self.requirements) for row in rows]
            equivalent["equivalent_ranks"] = [
                next((n for n, (canonical, local) in enumerate(zip(flags, alternate, strict=True), 1)
                      if canonical[i] or local[i]), None)
                for i in range(len(self.requirements))]
        unavailable = [i for i, (page, _) in enumerate(self.requirements)
                       if stage == "source" and any(row["page"] == page and row.get("raster_only")
                                                    for row in rows)]
        self.coverage.append(dict(stage=stage, supporting_ranks=ranks, candidates=len(rows),
                                  unobservable=unavailable, **equivalent,
                                  expected_page_ranks=[n for n, row in enumerate(rows, 1)
                                      if row.get("source_sha256") == self.source_digest
                                      and any(row["page"] == page for page, _ in self.requirements)]))
        super().track(stage, rows, scores)


def earliest_loss(stages, count):
    def observed(names, fact):
        measured = [row for row in stages if row["stage"] in names
                    and fact not in row.get("unobservable", [])]
        return (any(row["supporting_ranks"][fact] is not None for row in measured)
                if measured else None)

    serial = [
        ("source", {"source"}),
        ("extraction", {"extracted"}),
        ("index", {"indexed"}),
        ("retrieval", {"channel.dense", "channel.raw", "channel.normalized", "channel.bilingual",
                       "channel.identifiers", "channel.hybrid"}),
        ("fusion", {"fusion.generic"}),
        ("shortlist", {"candidate.shortlist"}),
        ("reranker_representation", {"rerank.input"}),
        ("reranker_output", {"rerank.output"}),
        ("context_selection", {"context.selected"}),
        ("context_budget", {"context.packed"}),
        ("generator", {"generation.sources"}),
        ("proposed_quote", {"candidate.quote"}),
        ("citation", {"citation.quote"}),
    ]
    # Skipping the neural stage or recovering evidence via a verified neighbor
    # is valid. Locate the first observed miss as well as later recovery.
    return [
        dict(first_absent=next((name for name, group in serial if observed(group, i) is False), None),
             recovered_in_context=observed({"context.packed"}, i),
             packed_but_not_cited=(observed({"generation.sources"}, i) is True
                                   and observed({"citation.quote"}, i) is False),
             proposed_but_not_verified=(observed({"candidate.quote"}, i) is True
                                        and observed({"citation.quote"}, i) is False))
        for i in range(count)
    ]


def compare_depths(worker, index, folder, question, diagnostics, extracted):
    from maintidoc.assistant.rerank_representation import generic_reranker_text

    texts = [generic_reranker_text(row, question, {}) for row in diagnostics.fused]
    rows = []
    if len(texts) < 20:
        return rows
    trials = [("compact", diagnostics.fused[:depth], texts[:depth]) for depth in (6, 10, 12, 20, 20, 12, 10, 6)]
    table = max((row for row in extracted if row.get("element_type") == "table"),
                key=lambda row: len(row["text"]), default=None)
    if table and len(table["text"]) > 280:
        inputs = [*diagnostics.fused[:11], table]
        compact = [*texts[:11], generic_reranker_text(table, question, {})]
        raw = [*texts[:11], table["text"][:1200]]
        trials.extend([
            ("table_compact", inputs, compact), ("table_long", inputs, raw),
            ("table_long", inputs, raw), ("table_compact", inputs, compact),
        ])
    for representation, inputs, trial in trials:
        depth = len(trial)
        start = perf_counter()
        result = worker(index, folder, "rerank", question=question, texts=trial,
                        worker_placement="cpu_fp32")
        order = sorted(range(depth), key=lambda i: -result["scores"][i])
        top = [inputs[i] for i in order[:5]]
        supported = exact_matches([row for row in top if row.get("source_sha256") == diagnostics.source_digest],
                                  diagnostics.requirements)
        wall_seconds = perf_counter() - start
        lengths = sorted(map(len, trial))
        batch = result["execution"]["rerank_batch_size"]
        padded_chars = sum(len(lengths[i:i + batch]) * max(lengths[i:i + batch])
                           for i in range(0, len(lengths), batch))
        rows.append(dict(depth=depth, representation=representation, seconds=wall_seconds,
                         execution=result["execution"], supported_at_5=supported,
                         lengths=list(map(len, trial)), padded_characters_estimate=padded_chars))
    return rows


def verified_generation(question, evidence, attachments, settings, app, result, titles, diagnostics):
    """Exercise the stock local generator, exact quotes and independent critic."""
    from filelock import FileLock
    from assistant_service import GPU_LOCK, generate, review_value
    from maintidoc.assistant.context_packing import document_titles_context
    from maintidoc.ingestion.model import IngestionError

    by_id = {item["evidence_id"]: item for item in evidence}
    with FileLock(GPU_LOCK, timeout=60), document_titles_context(titles):
        corpus.authorize(app, result)
        candidate, report = generate(question, evidence, attachments, settings["context"], False,
                                     candidate_only=True, generic_documentary=True)
        diagnostics.track("candidate.quote", (
            dict(by_id[claim["source_id"]], text=claim["quote"]) for claim in candidate["claims"]))
        answer = candidate
        if evidence:
            answer, review = review_value(question, candidate, evidence, attachments, settings["context"], False,
                                          generic_documentary=True, check_completeness=True)
            if review["prompt_sha256"] != report["prompt_sha256"]:
                raise IngestionError("CONSISTENCY_FAILED")
            report["review_seconds"] = review.get("review_seconds")
        corpus.authorize(app, result)
    citations = [dict(by_id[claim["source_id"]], text=claim["quote"]) for claim in answer["claims"]]
    return answer["decision"], citations, report


def run(output, only, sweep=None, with_generation=False, previous_run=None, previous_hash=None):
    from assistant_service import api, ensure_ollama, gpu_session, release_worker, runtime_request, worker

    output.mkdir(parents=True)
    verify_stores()
    before = live_snapshot()
    pinned = json.loads((RUN / "indexes.json").read_bytes())
    found = stored_reports("verification")
    documents = {doc["sha256"][:8]: doc for doc in active.documents()}
    sources, evidence = {}, {}
    for (arm, key), (index, iid, status, report) in found.items():
        if arm != "B":
            continue
        row, principal = index._active(active.SUBJECT, iid)
        receipt = pinned[f"B-{key}"]
        gen = report["generation_id"]
        if status != "ACTIVE" or iid != receipt["index_id"] or gen != receipt["generation_id"]:
            raise RuntimeError("R5 candidate binding changed")
        sha = receipt["source_sha256"]
        original = verify_pdf(index, active.SUBJECT, iid, row["policy_revision"], gen, sha)
        document = documents.get(key, {"sha256": sha, "path": str(RUN / "fixtures" / f"{key}.pdf")})
        job = dict(index_id=iid, generation_id=gen, status=status.replace("ACTIVE", "INDEXED"))
        first_pages = index.ingestion.profile_elements(active.SUBJECT, gen, policy_revision=row["policy_revision"])
        sources[key] = dict(index=index, row=row, principal=principal, document=document, job=job,
                            profile=corpus.profile(document, first_pages))
        with pymupdf.open(stream=original, filetype="pdf") as pdf:
            raw = []
            for number, page in enumerate(pdf, 1):
                text = page.get_text()
                raw.append(dict(page=number, text=text, source_sha256=sha,
                                raster_only=not text.strip() and bool(page.get_images())))
        elements = [dict(el, source_sha256=sha) for el in report["elements"]
                    if isinstance(el.get("text"), str) and el["text"].strip()]
        evidence[key] = (raw, elements, [r.payload for r in index.read(active.SUBJECT, iid, "text")])

    result_rows = []
    previous = {}
    if previous_run:
        data = previous_run.read_bytes()
        if sha256(data).hexdigest() != previous_hash:
            raise RuntimeError("Prior generation receipt digest mismatch")
        previous = {row["case"]: row for row in json.loads(data)}
    if with_generation:
        from r5_answers import DIGEST
        os.environ["MAINTIDOC_VLM_DIGEST"] = DIGEST
        ensure_ollama()
    for case, cohort, key, question, requirements in cases():
        if only and case not in only:
            continue
        selected = {k: value for k, value in sources.items()
                    if (k in {"hx", "scan"}) == (cohort == "independent")}
        by_sha = {source["document"]["sha256"]: source for source in selected.values()}
        app = SimpleNamespace(SUBJECT=active.SUBJECT, CANDIDATE_GENERIC_RANKING=True,
            documents=lambda: [s["document"] for s in by_sha.values()],
            state=lambda doc: by_sha[doc["sha256"]]["job"],
            service=lambda doc: by_sha[doc["sha256"]]["index"],
            api=api, gpu_session=gpu_session, worker=worker,
            release_cuda_worker=lambda: None)
        ordered = list(selected.values())
        result = dict(source_sha256=corpus.CORPUS_SHA, corpus_sources=corpus.manifest(ordered),
                      request=dict(documentary_only=True), evidence=[])
        diagnostics = EvidenceCapture(sources[key]["document"]["sha256"], requirements, EQUIVALENT_ROWS.get(case))
        for stage, payloads in zip(("source", "extracted", "indexed"), evidence[key], strict=True):
            diagnostics.track(stage, payloads)
        settings = documentary_settings(question, generic_documentary=True)
        token = CAPTURE.set(diagnostics)
        started = perf_counter()
        measurement = dict(case=case, question=question, target=key, requirements=requirements,
                           generation="not_run", final_citation="not_run")
        try:
            with private_execution(), runtime_request():
                prepared, attachments = corpus.prepare(app, ordered, result, question, settings["visual"], None,
                    settings["pages"], settings["images"], settings["context"], output, lambda _: None)
                prepare_seconds = perf_counter() - started
                dense = sorted(diagnostics.dense,
                               key=lambda pair: (-pair[1], pair[0]["document_id"], pair[0]["element_id"]))
                diagnostics.track("channel.dense_global", (row for row, _ in dense),
                                  [score for _, score in dense])
                if sweep == case:
                    save(output / "rerank-depths.json",
                         compare_depths(worker, ordered[0]["index"], output, question,
                                        diagnostics, evidence[key][1]))
            measurement.update(execution=prepared["execution"], packet=[
                {k: item[k] for k in ("element_id", "page", "source_sha256", "kind", "text_sha256")}
                for item in prepared["evidence"]], prepare_seconds=prepare_seconds,
                off_target_passages=sum(item["source_sha256"] != diagnostics.source_digest
                                        for item in prepared["evidence"]))
            if with_generation:
                prior = previous.get(case, {})
                if (not diagnostics.equivalent and prior.get("packet") == measurement["packet"]
                        and prior.get("question") == question
                        and prior.get("requirements") == [list(item) for item in requirements]
                        and prior.get("generation") in {"answer", "abstain", "clarify"}
                        and "generation_error" not in prior and not attachments):
                    stages = {"generation.sources", "citation.quote"}
                    diagnostics.coverage.extend(row for row in prior["stages"] if row["stage"] in stages)
                    measurement.update(generation=prior["generation"], final_citation=prior["final_citation"],
                                       reused_generation_from=previous_run.as_posix(),
                                       prior_generation_trace_sha256=previous_hash)
                    measurement["prior_generation_ranks"] = [
                        row for row in prior["ranks"] if row["stage"] in stages]
                else:
                    titles = {sha: source["profile"]["title"] for sha, source in by_sha.items()}
                    with private_execution():
                        decision, citations, report = verified_generation(
                            question, prepared["evidence"], attachments, settings, app, result, titles, diagnostics)
                    diagnostics.track("citation.quote", citations)
                    measurement.update(generation=decision, final_citation=len(citations),
                                       generation_seconds=report.get("generation_seconds"),
                                       review_seconds=report.get("review_seconds"))
        except Exception as error:
            failure_key = "generation_error" if "execution" in measurement else "error"
            measurement[failure_key] = getattr(error, "code", type(error).__name__)
            measurement["error_reason"] = getattr(error, "reason", None)
            measurement["failure_frames"] = [
                (Path(frame.filename).name, frame.name, frame.lineno)
                for frame in extract_tb(error.__traceback__)[-4:]]
        finally:
            CAPTURE.reset(token)
        measurement.update(seconds=perf_counter() - started, stages=diagnostics.coverage,
                           loss=earliest_loss(diagnostics.coverage, len(requirements)),
                           ranks=diagnostics.snapshot()["tracked_passages"])
        print(case, measurement.get("error", "complete"), f'{measurement["seconds"]:.2f}s', flush=True)
        result_rows.append(measurement)
        save(output / "traces.json", result_rows)
    release_worker()
    complete = [row for row in result_rows if "execution" in row]
    def tally(names, depth=None, *, equivalents=False):
        facts = questions = full = 0
        for row in complete:
            covered = [any(s["stage"] in names and (rank := (
                               s.get("equivalent_ranks", s["supporting_ranks"]) if equivalents
                               else s["supporting_ranks"])[i]) is not None
                           and (depth is None or rank <= depth) for s in row["stages"])
                       for i in range(len(row["requirements"]))]
            facts += sum(covered)
            questions += any(covered)
            full += all(covered)
        return dict(facts=facts, questions=questions, complete_questions=full)
    rerank = [row["execution"]["rerank"]["inference_api_seconds"] for row in complete
              if "inference_api_seconds" in row["execution"].get("rerank", {})
              and not row["execution"]["rerank"].get("cache_misses")]
    total_passages = sum(len(row["packet"]) for row in complete)
    extraneous = sum(row["off_target_passages"] for row in complete)
    after = live_snapshot()
    save(output / "active-pointers.json", dict(before=before, after=after, equal=before == after))
    save(output / "summary.json", dict(cases=len(result_rows), complete=len(complete),
        requirements=sum(len(row["requirements"]) for row in complete),
        dense_global_at_5=tally({"channel.dense_global"}, 5),
        dense_per_index_at_5=tally({"channel.dense"}, 5), bm25_per_index_at_5=tally({"channel.raw"}, 5),
        bilingual_at_5=tally({"channel.bilingual"}, 5),
        fusion_at_5=tally({"fusion.generic"}, 5), context=tally({"context.packed"}),
        generator=tally({"generation.sources"}), cited=tally({"citation.quote"}),
        context_with_equivalent_rows=tally({"context.packed"}, equivalents=True),
        cited_with_equivalent_rows=tally({"citation.quote"}, equivalents=True),
        generation_failures=sum("generation_error" in row for row in complete),
        rerank_inference_median=median(rerank) if rerank else None,
        retrieval_median=median(row["execution"]["timings"]["retrieval_seconds"] for row in complete)
            if complete else None,
        prepare_median=median(row["prepare_seconds"] for row in complete) if complete else None,
        off_target_document_passages=extraneous, packet_passages=total_passages,
        authenticated_latency=None, original_Q42="source absent from R5 binding"))
    return 0 if complete and len(complete) == len(result_rows) and before == after else 2


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cases", nargs="+")
    parser.add_argument("--sweep", help="Measure fixed 6/10/12/20 candidate prefixes for one case")
    parser.add_argument("--generate", action="store_true", help="Use the pinned local generator and critic")
    parser.add_argument("--reuse-generated", type=Path,
                        help="Reuse generator evidence for identical text packets from an earlier R6 run")
    parser.add_argument("--reuse-sha256")
    args = parser.parse_args()
    if bool(args.reuse_generated) != bool(args.reuse_sha256) or (args.reuse_generated and not args.generate):
        parser.error("--reuse-generated requires --generate and --reuse-sha256")
    os.environ.setdefault("MAINTIDOC_ASSISTANT_RUNTIME", "optimized")
    raise SystemExit(run(args.output, args.cases, args.sweep, args.generate,
                         args.reuse_generated, args.reuse_sha256))
