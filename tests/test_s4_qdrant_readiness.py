"""Replay the exact corrected outage case over its preserved real S2 index."""
import hashlib
import json
import os
from pathlib import Path
import sys
import pytest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts/phase1'))
from s4_runtime import service
from maintidoc.indexing.vectors import COLLECTIONS
import test_s2_honeywell as s2

pytestmark = [pytest.mark.requires_local_assets(kind="live_stack", services=("s4_harness",)), pytest.mark.live_stack]


def test_preserved_qdrant_outage_case_after_readiness_fix():
    folder=Path(os.environ['MAINTIDOC_S4_OUTPUT'])
    latest=json.loads((folder/'regression-s2/new-config.json').read_text(encoding='utf-8'))
    index=service(0,initialize=False)
    # Calls the full original test body: real stop, refusals, real restart,
    # then its corrected readiness check. No encoder/vector substitute.
    s2.test_real_qdrant_outage_fails_closed({'latest':latest,'index':index,'ing':index.ingestion})
    for kind in COLLECTIONS:
        points=index.read('reader',latest['index_id'],kind)
        assert len(points)==latest['counts'][kind]
        assert {str(p.id):p.payload['vector_sha256'] for p in points}==latest['vectors'][kind]
    original=index.ingestion.source('reader',latest['extraction_generation'])
    assert hashlib.sha256(original).hexdigest()==latest['source_sha256']==s2.SHA
    result={'junit_relative_path':os.environ.get('MAINTIDOC_READINESS_CASE_DIR','regression-s2-recheck02')+'/tests.xml','status':'PASS','corrects':'tests/test_s2_honeywell.py::test_real_qdrant_outage_fails_closed','index_id':latest['index_id'],'reused_real_index_without_fake_vectors':True,'real_stop_and_restart_replayed':True,'counts':latest['counts'],'all_point_ids_vector_hashes_and_original_source_verified':True}
    (folder/'qdrant-readiness-corrective.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
