"""Real Streamlit form -> authorized corpus -> VLM -> remote trace readback.

Run in the shell whose EU credentials passed smoke_langsmith.py. No secret
or business content is exported beyond the application's filtered telemetry.
"""
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'src'), str(ROOT/'scripts/phase1')]
from smoke_langsmith import safe_error, read_remote_runs
import maintidoc.observability as telemetry


def main():
    if len(sys.argv) == 3 and sys.argv[1] == '--readback-only':
        from verify_langsmith_readback import recover
        return recover(Path(sys.argv[2]))
    folder = ROOT/'data/observability'/('workflow-'+uuid4().hex)
    folder.mkdir(parents=True)
    latest = ROOT/'data/observability/latest-workflow.json'
    report = dict(status='RUNNING', stage='configuration',
                  started_at=datetime.now(timezone.utc).isoformat(),
                  proof=str(folder.relative_to(ROOT)))

    def save():
        raw = json.dumps(report, ensure_ascii=False, indent=2)
        (folder/'summary.json').write_text(raw, encoding='utf-8')
        temporary = latest.with_suffix('.tmp')
        temporary.write_text(raw, encoding='utf-8')
        temporary.replace(latest)
        print(json.dumps(dict(status=report['status'], stage=report['stage'],
                             proof=report['proof'])), flush=True)

    observer = None
    save()
    try:
        config = telemetry.Config.from_env()
        if config.mode != 'langsmith':
            raise ValueError('LANGSMITH_MODE_REQUIRED')
        config = replace(config, sample_rate=1.0)

        class Recorder(telemetry.Observer):
            def __init__(self):
                super().__init__(config)
                self.rows = []

            def emit(self, event):
                with self._lock:
                    self.rows.append(deepcopy(event))
                super().emit(event)

        observer = Recorder()
        telemetry._default = observer
        import assistant_service as app
        from manual_processing import documents
        from maintidoc.assistant.live_workflow import load_session
        from streamlit.testing.v1 import AppTest

        report['stage'] = 'streamlit_initialization'
        save()
        entries = documents()
        at = AppTest.from_file(str(ROOT/'streamlit_app.py'), default_timeout=900)
        at.session_state['active_manual'] = entries[0]['sha256']
        at.run()
        assert not at.exception, 'UI_INITIALIZATION_FAILED'
        at.text_area(key='assistant_question_text').set_value(
            'Quelle est la plage d’alimentation électrique du Searchline Excel ?')
        report['stage'] = 'real_retrieval_generation_verification'
        save()
        next(b for b in at.button if b.label == 'Poser la question').click()
        at.run(timeout=900)
        assert not at.exception, 'UI_EXECUTION_FAILED'
        assert 'assistant_result' in at.session_state, 'NO_APPLICATION_RESULT'
        result = at.session_state['assistant_result']
        app.authorize_result(entries[0], result)
        app.check_receipt(result)
        assert result['answer']['decision'] == 'answer', 'NO_GROUNDED_ANSWER'
        assert result['answer']['claims'], 'NO_VERIFIED_CLAIMS'
        searchline = next(d['sha256'] for d in entries if d['pages'] == 110)
        cited = {c['source_id'] for c in result['answer']['claims']}
        assert any(e['source_sha256'] == searchline and e['page'] == 66
                   and e['evidence_id'] in cited for e in result['evidence']), 'EXPECTED_SOURCE_NOT_CITED'
        assert not result['execution']['review'].get('validation_refusal'), 'SUPPORT_REFUSED'
        assert result['execution']['budget']['mcp'] == 0, 'UNEXPECTED_MCP'
        assert not result['orchestration']['ticket_draft'], 'UNEXPECTED_DRAFT'
        assert any('Réponse documentaire' in m.value for m in at.markdown), 'ANSWER_NOT_RENDERED'
        restored = load_session(entries[0], result['orchestration']['session_id'])
        assert restored['answer'] == result['answer'], 'RESUME_ANSWER_CHANGED'
        assert restored['execution']['budget'] == result['execution']['budget'], 'RESUME_BUDGET_CHANGED'
        report.update(application_verified=True, ui_render_verified=True, resume_verified=True,
                      application_trace=result['trace'], budget=result['execution']['budget'])
        report['stage'] = 'remote_readback'
        save()
        roots = [r for r in observer.rows if r['name'] == 'request.documentary'
                 and r['correlation_id'] == result['correlation_id'] and r['parent_run_id'] is None]
        assert len(roots) == 1, 'TRACE_ROOT_NOT_FOUND'
        root = roots[0]
        rows = [r for r in observer.rows if r['trace_id'] == root['trace_id']]
        (folder/'filtered-spans.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')
        expected = {'request.documentary', 'retrieval.corpus', 'retrieval.hybrid',
                    'retrieval.encode', 'retrieval.rerank', 'answer.generate', 'answer.verify',
                    'graph.verifier_acces', 'graph.recherche_rag', 'graph.verification_references'}
        assert expected <= {r['name'] for r in rows}, 'INCOMPLETE_LOCAL_TRACE'
        assert all(r['status'] == 'ok' for r in rows), 'TRACE_OPERATION_FAILED'
        deadline = time.monotonic()+45
        while observer._queue.unfinished_tasks and time.monotonic() < deadline:
            time.sleep(0.1)
        observer.close(timeout=2)
        report.update(accepted=observer.accepted, failed=observer.failed, dropped=observer.dropped)
        assert not observer.failed and not observer.dropped, 'EXPORT_INCOMPLETE'
        client = telemetry._client(config)
        try:
            project = client.read_project(project_name=config.project)
            remote_runs = read_remote_runs(client, str(project.id), [r['run_id'] for r in rows])
            for row in rows:
                remote = remote_runs[row['run_id']]
                assert remote.name == row['name'], 'REMOTE_NAME_MISMATCH'
                assert str(remote.trace_id) == root['trace_id'], 'REMOTE_TRACE_MISMATCH'
                assert remote.inputs in ({}, None) and remote.outputs in ({}, None), 'RAW_CONTENT_DETECTED'
        finally:
            client.close(timeout=0.2)
        (folder/'filtered-spans.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')
        report.update(status='FULL_WORKFLOW_REMOTE_VERIFIED', stage='complete',
                      run_id=root['run_id'], remote_spans_verified=len(rows))
    except Exception as error:
        report.update(status='FAILED', **safe_error(error))
        if isinstance(error, AssertionError):
            report['check'] = str(error)  # Only fixed assertions above.
    finally:
        if observer is not None:
            observer.close(timeout=2)
        report['finished_at'] = datetime.now(timezone.utc).isoformat()
        save()
    print(json.dumps(report, ensure_ascii=False), flush=True)
    return 0 if report['status'] == 'FULL_WORKFLOW_REMOTE_VERIFIED' else 1


if __name__ == '__main__':
    raise SystemExit(main())
