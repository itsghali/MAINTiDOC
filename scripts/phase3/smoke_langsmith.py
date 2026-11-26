"""Authenticated, content-free smoke test. Run in the configured shell."""
import json
import asyncio
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))

from maintidoc.observability import Config, Observer, _client, span, use_observer


def safe_error(error):
    result = {'error_type': type(error).__name__}
    seen = set()
    while error is not None and id(error) not in seen:
        seen.add(id(error))
        response = getattr(error, 'response', None)
        status = getattr(response, 'status_code', None)
        if isinstance(status, int):
            result['http_status'] = status
            # Match fixed phrases only; never return server text or credentials.
            body = getattr(response, 'text', '').lower()
            reasons = {
                'org_scoped_key_requires_workspace': 'WORKSPACE_ID_REQUIRED',
                'invalid api key': 'INVALID_API_KEY',
                'invalid api-key': 'INVALID_API_KEY',
                'invalid token': 'INVALID_TOKEN',
                'expired': 'KEY_OR_SESSION_EXPIRED',
                'insufficient permissions': 'INSUFFICIENT_PERMISSIONS',
                'invalid tenant': 'INVALID_WORKSPACE',
            }
            for phrase, code in reasons.items():
                if phrase in body:
                    result['reason'] = code
                    break
            break
        error = error.__cause__ or error.__context__
    return result


REMOTE_FIELDS = ['ID', 'NAME', 'TRACE_ID', 'INPUTS', 'OUTPUTS',
                 'PARENT_RUN_IDS', 'METADATA', 'ERROR', 'IS_ROOT']


def query_remote_runs(client, project_id, **bounds):
    """Await and consume the modern SDK's async cursor paginator."""
    async def collect():
        params = dict(project_ids=[str(project_id)], selects=REMOTE_FIELDS,
                      page_size=100, **bounds)
        runs = []
        async for run in client.runs.query(**params):
            runs.append(run)
            if len(runs) > 1000:
                raise AssertionError('REMOTE_QUERY_TOO_BROAD')
        return runs
    return asyncio.run(collect())


def read_remote_runs(client, project_id, run_ids):
    expected = set(run_ids)
    found = {str(run.id): run for run in query_remote_runs(
        client, project_id, ids=list(expected))}
    if set(found) != expected:
        raise AssertionError('REMOTE_RUNS_MISSING')
    return found


def main():
    required = ('LANGSMITH_API_KEY', 'LANGSMITH_ENDPOINT', 'LANGSMITH_PROJECT')
    missing = [name for name in required if not os.getenv(name, '').strip()]
    if missing:
        print(json.dumps({'status': 'CONFIGURATION_MISSING', 'variables': missing}))
        return 1
    if not os.environ['LANGSMITH_API_KEY'].strip().startswith('lsv2_'):
        print(json.dumps({'status': 'KEY_FORMAT_UNRECOGNIZED',
                          'hint': 'Paste only the LangSmith key at the secure prompt.'}))
        return 1
    try:
        from dataclasses import replace
        config = replace(Config.from_env(), mode='langsmith', sample_rate=1.0)
        export_errors = []

        def client_factory(settings):
            client = _client(settings)

            class CheckedClient:
                def create_run(self, **kwargs):
                    try:
                        return client.create_run(**kwargs)
                    except Exception as error:
                        export_errors.append(safe_error(error))
                        raise

                def close(self, **kwargs):
                    client.close(**kwargs)

            return CheckedClient()

        observer = Observer(config, client_factory)
        with use_observer(observer), span('request.documentary') as root:
            with span('retrieval.hybrid') as child:
                pass
        # Runtime shutdown intentionally drops queued events after two seconds.
        # A connectivity test must allow cold SDK/network setup before shutdown.
        deadline = time.monotonic() + 30
        while observer._queue.unfinished_tasks and time.monotonic() < deadline:
            time.sleep(0.1)
        observer.close(timeout=2)
        result = dict(status='EXPORT_FAILED' if observer.failed or observer.dropped else 'EXPORT_SUBMITTED',
                      accepted=observer.accepted, failed=observer.failed, dropped=observer.dropped)
        if export_errors:
            result['export_errors'] = export_errors
        client = _client(config)
        try:
            for attempt in range(6):
                try:
                    project = client.read_project(project_name=config.project)
                    read_remote_runs(client, str(project.id), (root.run_id, child.run_id))
                    if not observer.failed and not observer.dropped:
                        result.update(status='REMOTE_VERIFIED', run_id=root.run_id)
                    break
                except Exception as error:
                    result['readback_error'] = safe_error(error)
                    if attempt < 5:
                        time.sleep(1)
            if result['status'] == 'EXPORT_SUBMITTED':
                result['status'] = 'READBACK_UNVERIFIED'
        finally:
            client.close(timeout=0.2)
    except Exception as error:
        # Never print raw exceptions: SDK errors may contain request details.
        result = dict(status='SMOKE_FAILED', **safe_error(error))
    print(json.dumps(result))
    return 0 if result['status'] == 'REMOTE_VERIFIED' else 1


if __name__ == '__main__':
    raise SystemExit(main())
