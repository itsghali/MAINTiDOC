"""Recover readback of an existing real workflow; never run a model."""
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path

from smoke_langsmith import ROOT, safe_error, query_remote_runs
from maintidoc.observability import Config, _client


def recover(summary):
    original = json.loads(summary.read_text(encoding='utf-8'))
    report = dict(original, status='READBACK_RUNNING',
                  recovery_started_at=datetime.now(timezone.utc).isoformat(),
                  original_summary=str(summary), new_inference=False)
    report.pop('error_type', None)
    target = summary.parent/'readback-recovery.json'
    try:
        assert all(original.get(k) for k in ('application_verified', 'ui_render_verified', 'resume_verified')), 'APPLICATION_NOT_VERIFIED'
        result = json.loads((ROOT/original['application_trace']/'result.json').read_text(encoding='utf-8'))
        import assistant_service as app
        from manual_processing import documents
        app.authorize_result(documents()[0], result)
        app.check_receipt(result)
        config = Config.from_env()
        assert config.mode == 'langsmith', 'LANGSMITH_MODE_REQUIRED'
        client = _client(config)
        try:
            project = client.read_project(project_name=config.project)
            candidates = query_remote_runs(client, project.id,
                min_start_time=datetime.fromisoformat(original['started_at']),
                max_start_time=datetime.fromisoformat(original['finished_at'])+timedelta(seconds=1))
            runs = [r for r in candidates if (r.metadata or {}).get('correlation_id') == result['correlation_id']]
            required = {'request.documentary', 'retrieval.corpus', 'retrieval.hybrid',
                        'retrieval.encode', 'retrieval.rerank', 'answer.generate', 'answer.verify',
                        'graph.verifier_acces', 'graph.recherche_rag', 'graph.verification_references'}
            roots = [r for r in runs if r.name == 'request.documentary' and str(r.id) == str(r.trace_id)]
            assert len(roots) == 1, 'REMOTE_ROOT_MISSING'
            root = roots[0]
            assert required <= {r.name for r in runs}, 'REMOTE_STAGES_MISSING'
            ids = {str(r.id) for r in runs}
            for run in runs:
                assert str(run.trace_id) == str(root.id), 'REMOTE_TRACE_MISMATCH'
                assert set(run.parent_run_ids or []) <= ids, 'REMOTE_PARENT_MISSING'
                assert not run.error, 'REMOTE_SPAN_FAILED'
                assert run.inputs in ({}, None) and run.outputs in ({}, None), 'RAW_CONTENT_DETECTED'
            report.update(status='FULL_WORKFLOW_REMOTE_VERIFIED', stage='complete',
                          run_id=str(root.id), remote_spans_verified=len(runs),
                          stages_verified=sorted({r.name for r in runs}))
        finally:
            client.close(timeout=0.2)
    except Exception as error:
        report.update(status='READBACK_FAILED', **safe_error(error))
        if isinstance(error, AssertionError):
            report['check'] = str(error)
    report['recovery_finished_at'] = datetime.now(timezone.utc).isoformat()
    raw = json.dumps(report, ensure_ascii=False, indent=2)
    if target.exists():
        archive = target.with_name('readback-recovery-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
        archive.write_bytes(target.read_bytes())
    target.write_text(raw, encoding='utf-8')
    (ROOT/'data/observability/latest-workflow.json').write_text(raw, encoding='utf-8')
    print(raw, flush=True)
    return 0 if report['status'] == 'FULL_WORKFLOW_REMOTE_VERIFIED' else 1
