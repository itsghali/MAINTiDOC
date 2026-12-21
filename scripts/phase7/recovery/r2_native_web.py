"""Pair native Python and browser turns in one authenticated test runtime."""
import argparse
import hashlib
import json
import logging
import os
import subprocess
import threading
import time
from pathlib import Path
from unittest.mock import patch

import uvicorn

from r1b_live_support import runtime_copy, snapshot
from maintidoc.assistant.corpus import manifest, open_sources
from maintidoc.observability import capture_request_diagnostics, correlation_id, span
from maintidoc.security import web
from maintidoc.security.documents import public_result
from maintidoc.security.governance import Policy
from maintidoc.security.identity import SecurityError
from maintidoc.ingestion.model import IngestionError


ROOT = Path(__file__).resolve().parents[3]
ORIGIN = 'http://127.0.0.1:18506'
BINDING_FIELDS = ('source_sha256', 'index_id', 'generation_id')


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def bindings(rows):
    return sorted({tuple(row[key] for key in BINDING_FIELDS) for row in rows})


def record_turn(result, settings, question, elapsed, capture):
    execution = result['execution']
    retrieval = execution.get('retrieval') or {}
    generation = execution.get('generation') or {}
    review = execution.get('review') or {}
    snapshot = capture.snapshot()
    return dict(correlation_id=correlation_id(), question=question, settings=settings,
                duration_seconds=elapsed, bindings=bindings(result.get('corpus_sources', [])),
                policy_revisions=sorted((row['source_sha256'], row['policy_revision'])
                                        for row in result.get('corpus_sources', [])),
                retrieval={key: retrieval[key] for key in ('candidate_route', 'candidate_count',
                           'candidate_rerank_depth', 'rerank_placement', 'candidate_rerank_fallback')
                           if key in retrieval},
                generation={key: generation[key] for key in ('prompt_sha256', 'compact_documentary',
                            'linked_quotes') if key in generation},
                review={key: review[key] for key in ('prompt_sha256', 'critique', 'validation_refusal')
                        if key in review},
                packet=[{key: row[key] for key in ('source_sha256', 'generation_id', 'index_id', 'page',
                         'kind', 'text', 'evidence_id', 'text_sha256') if key in row}
                        for row in result.get('evidence', [])],
                public=public_result(result), trace=snapshot)


def usage(gov, subject):
    window = int(time.time()) // gov.policy.window_seconds
    with gov.db() as conn:
        rows = conn.execute('SELECT kind,amount FROM usage WHERE actor=? AND window=?',
                            (gov.actor(subject), window)).fetchall()
    return {'window': window, 'used': dict(rows)}


def finish_comparison(browser, observations, expected):
    pairs = []
    for pair in browser['cases']:
        native = observations[pair['native']['session_id']]
        served = observations[pair['web']['session_id']]
        if native['bindings'] != expected or served['bindings'] != expected:
            raise ValueError('Document generation changed in a paired turn')
        if native['policy_revisions'] != served['policy_revisions']:
            raise ValueError('Authorization policy revision changed in a paired turn')
        if native['question'] != pair['question'] or served['question'] != pair['question']:
            raise ValueError('Native and Web questions differ')
        if any(pair['web'][key] != served['public'][key] for key in ('answer', 'evidence', 'budget')):
            raise ValueError('The published Web result differs from its observed backend result')
        n, w = native['public'], served['public']
        pairs.append(dict(case=pair['id'], first=pair['first'], native=native, web=served,
                          browser_visible_ms=pair['browser_visible_ms'],
                          settings_match=native['settings'] == served['settings'],
                          ranking_match=native['retrieval'] == served['retrieval'],
                          packed_passages_match=native['packet'] == served['packet'],
                          generator_prompts_match=native['generation'] == served['generation'],
                          decisions_match=n['answer']['decision'] == w['answer']['decision'],
                          published_claims_match=n['answer']['claims'] == w['answer']['claims'],
                          call_budget_matches=n['budget'] == w['budget']))
    return pairs


def ollama_model(base):
    tags = base.api(base.OLLAMA, '/api/tags', timeout=5)['models']
    active = base.api(base.OLLAMA, '/api/ps', timeout=5)['models']
    return {'model': base.MODEL, 'digest': next(row['digest'] for row in tags if row['name'] == base.MODEL),
            'resident': [{key: row[key] for key in ('size_vram', 'context_length') if key in row}
                         for row in active if row['name'] == base.MODEL]}


def run(args):
    out = args.output.resolve()
    out.mkdir(parents=True)
    expected = sorted((row['source_sha256'], row['index_id'], row['generation_id'])
                      for row in read(args.bindings))
    cases = {row['id']: row['question'] for row in read(args.cases)['cases']}
    if len(expected) != 4 or not 1 <= len(cases) <= 5:
        raise ValueError('Use the four frozen generations and at most five paired questions')
    private = out / 'private' / 'runtime.json'
    runtime_copy(args.runtime, private, out, [
        'MAINTIDOC_DOCUMENTARY_PROFILE=interactive', 'MAINTIDOC_IDP_RECHECK_SECONDS=0',
        'MAINTIDOC_RECOVERY_RANK_TRACE=0', 'MAINTIDOC_STARTUP_PREWARM=1',
        'MAINTIDOC_OBSERVABILITY_MAX_EVENTS=1000000', 'MAINTIDOC_OBSERVABILITY_MAX_BYTES=200000000',
    ], preserve_quota=True)
    config = read(private)
    if config.get('MAINTIDOC_WEB_ORIGIN') != ORIGIN or config.get('MAINTIDOC_GOVERNANCE_POLICY'):
        raise ValueError('Requires the standard loopback runtime and quota policy')
    os.environ.update(config)

    components = {}
    create_app = web.create_app

    def remember(*args, **kwargs):
        components.update(kwargs)
        return create_app(*args, **kwargs)

    # Capture the production factory's objects. The ASGI app, routes and security
    # dependencies are created by the unmodified factory.
    with patch.object(web, 'create_app', remember):
        app = web.from_environment()
    sessions = components['sessions']
    gov = components['governance']
    documentary = components['documentary']
    readiness = components['health_state']['readiness']
    if gov.policy != Policy():
        raise ValueError('The two paths must share the normal quota ledger')
    observations = {}
    execute = documentary.execute

    def observed_execute(scoped, question, *args, **kwargs):
        started = time.perf_counter()
        with capture_request_diagnostics(all_passages=True) as capture:
            result, settings = execute(scoped, question, *args, **kwargs)
        session_id = result['orchestration']['session_id']
        turn = record_turn(result, settings, question, time.perf_counter() - started, capture)
        observations[session_id] = turn
        (out / 'turns' / f'{session_id}.json').write_text(json.dumps(turn, ensure_ascii=False), encoding='utf-8')
        return result, settings

    (out / 'turns').mkdir()
    documentary.execute = observed_execute
    server = uvicorn.Server(uvicorn.Config(app, host='127.0.0.1', port=18506,
                                           proxy_headers=False, access_log=False, log_level='warning'))
    thread = threading.Thread(target=server.run)
    thread.start()
    before = after = resident_before = model_before = None
    used_cases = set()
    try:
        with subprocess.Popen(['node', str(ROOT / 'frontend/e2e/r2-native-web.mjs'), str(args.login_dir.resolve()),
                               str(args.cases.resolve()), str(out)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=None, text=True, encoding='utf-8') as browser:
            for line in browser.stdout:
                request = json.loads(line)
                try:
                    # Credentials stay in the private inherited pipe and local variables.
                    cookie = request['cookie']
                    auth_started = time.perf_counter()
                    token, who, _ = sessions.resolve(cookie)
                    auth_ms = 1000 * (time.perf_counter() - auth_started)

                    def guard():
                        sessions.guard(cookie, token, who)
                        gov.assert_not_erased(who.subject)

                    scoped = documentary.scoped(who, guard)
                    if request['action'] == 'prepare':
                        guard()
                        current = usage(gov, who.subject)
                        remaining = gov.policy.requests - current['used'].get('requests', 0)
                        ready = remaining >= 2 * len(cases)
                        if ready:
                            sources, _ = open_sources(scoped, start_stores=False)
                            if bindings(manifest(sources)) != expected:
                                raise ValueError('Authorized source generations differ from the frozen binding')
                            model_before = ollama_model(documentary.base)
                            before = current
                            resident_before = snapshot()
                        response = dict(remaining=remaining, ready=ready)
                    elif request['action'] == 'finish':
                        guard()
                        after = usage(gov, who.subject)
                        response = {'ok': True}
                    elif request['action'] == 'ask' and before is not None:
                        case = request['id']
                        if case not in cases or case in used_cases:
                            raise ValueError('Invalid fixture case')
                        used_cases.add(case)
                        with readiness.admitted(), span('request.documentary'):
                            raw, _ = documentary.execute(scoped, cases[case])
                        response = dict(session_id=raw['orchestration']['session_id'], auth_ms=auth_ms)
                    else:
                        raise ValueError('Invalid native operation')
                except (IngestionError, SecurityError, ValueError) as error:
                    response = {'error': getattr(error, 'code', 'INVALID_PARITY_OPERATION')}
                browser.stdin.write(json.dumps(response) + '\n')
                browser.stdin.flush()
            if browser.wait() != 0:
                raise RuntimeError('Browser parity harness failed')
        capture = read(out / 'browser-comparison.json')
        start, end = capture['runtime_start'], capture['runtime_end']
        if (any(start[key] != end[key] for key in ('runtime_stamp', 'inference_fingerprint'))
                or start['drift_detected'] or end['drift_detected']):
            raise ValueError('Runtime changed during the paired comparison')
        if len(capture['cases']) != len(cases) or before['window'] != after['window']:
            raise ValueError('Incomplete comparison or quota window changed')
        if after['used']['requests'] - before['used'].get('requests', 0) != 2 * len(cases):
            raise ValueError('The normal quota ledger did not record both arms')
        model_after = ollama_model(documentary.base)
        if model_before != model_after:
            raise ValueError('Ollama model or residency changed during comparison')
        pairs = finish_comparison(capture, observations, expected)
        evidence = dict(manifest_sha256=hashlib.sha256(args.cases.read_bytes()).hexdigest(), bindings=expected,
                        quota_policy=gov.policy.model_dump(), quota_before=before, quota_after=after,
                        idp_recheck_seconds=0, resident_before=resident_before, resident_after=snapshot(),
                        runtime=end, ollama=model_after, pairs=pairs)
        (out / 'comparison.json').write_text(json.dumps(evidence, ensure_ascii=False), encoding='utf-8')
        print(f'Completed {len(pairs)} native/Web pairs under the existing quota')
    finally:
        server.should_exit = True
        thread.join()
        documentary.base.release_worker()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('runtime', 'login-dir', 'bindings', 'cases', 'output'):
        parser.add_argument('--' + name, required=True, type=Path)
    logging.getLogger('maintidoc.security.oidc').setLevel(logging.WARNING)
    run(parser.parse_args())
