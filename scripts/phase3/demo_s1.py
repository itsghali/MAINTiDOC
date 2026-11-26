"""Replay recorded P2 evidence through real S1 graph; TEST_ONLY service ports.

No current documentary authorization, model inference, MCP or UI proof implied.
"""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
from uuid import uuid4

os.environ['LANGSMITH_TRACING'] = 'false'
os.environ['LANGCHAIN_TRACING_V2'] = 'false'
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))
from maintidoc.assistant.grounding import check_receipt, parse_message
from maintidoc.assistant.orchestration import Ports, build_graph


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trace', type=Path)
    args = parser.parse_args()
    result_path = args.trace / 'result.json'
    review_path = args.trace / 'support-response.json'
    prior = json.loads(result_path.read_text(encoding='utf-8'))
    check_receipt(prior)
    review = parse_message(json.loads(review_path.read_text(encoding='utf-8')))
    calls = []
    def history(request):
        calls.append(dict(tool='get_equipment_history', equipment_id=request.equipment_id,
                          service='TEST_ONLY', transport='NONE'))
        return dict(equipment_id=request.equipment_id, records=[])
    graph = build_graph(Ports(
        authorize=lambda r: r.user_id == 'TEST_ONLY-replay', assess=lambda r: 'ready',
        retrieve=lambda r: deepcopy(prior['evidence']), get_equipment_history=history,
        generate=lambda r,e: deepcopy(prior['answer']), review=lambda r,a,e: deepcopy(review)))
    config = dict(configurable=dict(thread_id=str(uuid4())))
    result = graph.invoke(dict(request=dict(user_id='TEST_ONLY-replay', groups=['TEST_ONLY'],
        equipment_id='TEST_ONLY-Searchline', query=prior['question'])), config)
    pending = graph.get_state(config).next
    assert result['status'] == 'awaiting_approval'
    assert pending == ('interruption_approbation_humaine',)
    assert len(calls) == 1 and result['ticket_draft']['equipment_id'] == 'TEST_ONLY-Searchline'
    report = dict(status='PASS', scope='REAL_GRAPH_RECORDED_P2_PORTS_TEST_ONLY_HISTORY',
        new_inference=False, real_mcp=False, current_source_authorization=False,
        events=result['events'], calls=calls, pending=list(pending),
        ticket_draft=result['ticket_draft'], counters=dict(mcp=result['mcp_calls'],model=result['model_calls']),
        inputs={str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in [result_path,review_path]})
    folder = Path('data/phase3/s1') / ('demo-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid4().hex[:8])
    folder.mkdir(parents=True)
    (folder/'summary.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(dict(status=report['status'], report=str(folder/'summary.json'))))


if __name__ == '__main__':
    main()
