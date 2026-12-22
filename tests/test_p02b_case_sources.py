"""P02b (CHG-0464): versioned case files resolve name hints to source SHA-256."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts/phase7/recovery'))

SAN = 'caec09fa5cadf68924ac1c75194498aaa9329d8c5e5cf1071939b3b50002b3f9'
CB200 = '7f77a2ba96cb95761ba6cc5e107b3b67c4c0936d1f244a702209be74cb589335'


def _turn(document_id, page=2):
    return dict(case_id='c', state='complete', accepted_status=202, decision='answer',
                claims=[dict(statement='Aucun type de protection RAID n\u2019est sp\u00e9cifi\u00e9.', source_id='S1',
                             quote='details RAID non specifies')],
                evidence=[dict(id='S1', page=page, document_id=document_id,
                               text='Protection donnees | Groupe de disques protege ; details RAID non specifies')])


def _case(**requirement):
    return dict(id='c', expected_decision='answer', required_facts=[],
                required_sources=[dict(document_id_contains=['san-lab', 'san-man-001'], pages=[2, 4], advisory=False,
                                       **requirement)])


def test_name_hint_alone_misses_opaque_ui_id():
    from eval_protocol import evaluate_turn
    assert 'MISSING_REQUIRED_SOURCE' in evaluate_turn(_turn('ui-' + SAN), _case())['failures']


def test_resolved_sha_matches_ui_id_and_rejects_other_document_or_page():
    from eval_protocol import evaluate_turn
    case = _case(document_sha256=[SAN])
    assert 'MISSING_REQUIRED_SOURCE' not in evaluate_turn(_turn('ui-' + SAN), case)['failures']
    assert 'MISSING_REQUIRED_SOURCE' in evaluate_turn(_turn('ui-' + CB200), case)['failures']
    assert 'MISSING_REQUIRED_SOURCE' in evaluate_turn(_turn('ui-' + SAN, page=7), case)['failures']


def test_resolver_writes_new_version_and_keeps_v1(tmp_path):
    v1 = tmp_path / 'cases-v1.json'
    v1.write_text(json.dumps(dict(cohort='x', cases=[_case() | dict(id='c')])), encoding='utf-8')
    catalogue = tmp_path / 'catalogue.json'
    catalogue.write_text(json.dumps(dict(documents=[
        dict(sha256=SAN, document_id='import-' + SAN, label='Manuel_Maintenance_SAN.pdf'),
        dict(sha256=CB200, document_id='import-' + CB200, label='compresseur.pdf')])), encoding='utf-8')
    profiles = tmp_path / 'profiles.json'
    profiles.write_text(json.dumps({SAN: dict(excerpts=[dict(page=1, element_id='a', text='MAINTiDOC / SAN-LAB 2000')]),
                                    CB200: dict(excerpts=[dict(page=1, element_id='a', text='Compresseur fictif CB-200')])}),
                        encoding='utf-8')
    before = v1.read_bytes()
    out = tmp_path / 'cases-v2.json'
    subprocess.run([sys.executable, str(ROOT / 'scripts/phase7/recovery/p02b_resolve_case_sources.py'), '--cases', str(v1),
                    '--catalogue', str(catalogue), '--profiles', str(profiles), '--out', str(out)], check=True,
                   capture_output=True)
    assert v1.read_bytes() == before
    v2 = json.loads(out.read_text(encoding='utf-8'))
    assert v2['version'] == 2 and v2['cases'][0]['required_sources'][0]['document_sha256'] == [SAN]
    assert v2['resolution'][0]['by_hint'] == 'san-lab'
