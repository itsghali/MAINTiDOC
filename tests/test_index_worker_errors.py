"""Error classification without loading models or recording input contents."""
import json
import sys
import pytest
from filelock import Timeout
from maintidoc.indexing import worker
from maintidoc.ingestion.model import IngestionError

@pytest.mark.parametrize('error,code,kind',[(Timeout('private-path'),'RESOURCE_LIMIT','GpuLockTimeout'),(RuntimeError('private-document-text'),'ENCODING_FAILED','RuntimeError'),(IngestionError('MODEL_UNAVAILABLE'),'MODEL_UNAVAILABLE',None)])
def test_safe_worker_error_metadata(tmp_path,monkeypatch,error,code,kind):
    request=tmp_path/'request.json';output=tmp_path/'result.json'
    request.write_text('{}')
    monkeypatch.setattr(sys,'argv',['worker',str(request),str(output)])
    def fail(payload):raise error
    monkeypatch.setattr(worker,'run',fail)
    worker.main()
    result=json.loads(output.read_text())
    assert result['error']==code
    assert result.get('error_type')==kind
    assert 'private' not in output.read_text()
