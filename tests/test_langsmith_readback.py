"""Modern SDK readback, exercised through its real HTTP parser/paginator."""
import asyncio
import json
from pathlib import Path
import sys
from types import SimpleNamespace

from langsmith._base_client import httpx
import pytest
from langsmith._internal._openapi_auth import AsyncClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts/phase3'))
from smoke_langsmith import query_remote_runs, read_remote_runs


async def synthetic_headers():
    return {'X-API-Key': 'synthetic'}


def test_modern_sdk_awaits_pages_and_requests_fields():
    calls = []

    def response(request):
        body = json.loads(request.content)
        calls.append(body)
        assert request.url.path == '/api/v2/runs/query'
        assert body['project_ids'] == ['project']
        assert {'NAME', 'METADATA', 'PARENT_RUN_IDS', 'INPUTS', 'OUTPUTS'} <= set(body['selects'])
        first = not body.get('cursor')
        run_id = 'root' if first else 'child'
        return httpx.Response(200, json=dict(items=[dict(
            id=run_id, name='request.documentary' if first else 'retrieval.hybrid',
            trace_id='root', inputs={}, outputs={}, error=None,
            parent_run_ids=[] if first else ['root'],
            metadata={'correlation_id': 'synthetic'})],
            next_cursor='page2' if first else None))

    api = AsyncClient(header_provider=synthetic_headers, api_key='synthetic', base_url='https://example.test',
                      http_client=httpx.AsyncClient(transport=httpx.MockTransport(response)))
    try:
        runs = query_remote_runs(SimpleNamespace(runs=api.runs), 'project', min_start_time='2026-11-15T09:00:00Z')
        assert [r.id for r in runs] == ['root', 'child']
        assert runs[1].parent_run_ids == ['root']
        assert runs[0].metadata['correlation_id'] == 'synthetic'
        assert runs[0].inputs == runs[0].outputs == {}
        assert len(calls) == 2 and calls[1]['cursor'] == 'page2'
    finally:
        asyncio.run(api.close())


def test_missing_remote_run_cannot_report_success():
    def response(request):
        assert set(json.loads(request.content)['ids']) == {'root', 'missing'}
        return httpx.Response(200, json={'items': [{'id': 'root'}], 'next_cursor': None})

    api = AsyncClient(header_provider=synthetic_headers, api_key='synthetic', base_url='https://example.test',
                      http_client=httpx.AsyncClient(transport=httpx.MockTransport(response)))
    try:
        with pytest.raises(AssertionError, match='REMOTE_RUNS_MISSING'):
            read_remote_runs(SimpleNamespace(runs=api.runs), 'project', ['root', 'missing'])
    finally:
        asyncio.run(api.close())
