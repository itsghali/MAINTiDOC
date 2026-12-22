"""Real VLM identification gate on a traced, label-free image region.

The crop contains genuine source pixels but is a controlled test view, not an
unmodified field photo. The original registered image is never changed.
"""
from pathlib import Path
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2] / "src"))
from maintidoc.config import get_runtime_settings as _runtime_settings  # noqa: E402
MODEL_ROOT = _runtime_settings().model_root  # configured model root (MAINTIDOC_MODEL_ROOT)
from datetime import datetime,timezone
import hashlib
import json
import sys
import traceback
import uuid

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/phase1'));sys.path.insert(0,str(ROOT/'scripts/phase2'))
import assistant_service as app
from manual_processing import documents,ready_service,state,SUBJECT
from verify_grounding import piece
from maintidoc.assistant.grounding import authorize_packet
from maintidoc.ingestion.model import IngestionError


def main():
    folder=ROOT/'data/phase2/s3'/('unknown-photo-'+uuid.uuid4().hex);folder.mkdir(parents=True)
    image_dir=ROOT/'data/phase2/s3/unknown-photo-control'
    provenance=json.loads((image_dir/'provenance.json').read_text(encoding='utf-8'))
    raw=(image_dir/'authorized-image-region.png').read_bytes()
    sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
    assert hashlib.sha256(raw).hexdigest()==provenance['derived_sha256']
    assert sha(ROOT/provenance['parent_path'])==provenance['parent_sha256']
    files=sorted((ROOT/'src/maintidoc/assistant').glob('*.py'))+sorted((ROOT/'prompts').glob('*.yaml'))
    files += [ROOT/'scripts/phase1/assistant_service.py',Path(__file__)]
    hashes={str(p.relative_to(ROOT)):sha(p) for p in files}
    for p in files:
        target=folder/'code'/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(p.read_bytes())
    report=dict(status='RUNNING',provenance=provenance,code_sha256=hashes,human_closure='PENDING')
    print('EVIDENCE '+str(folder.relative_to(ROOT)),flush=True)
    try:
        manual=next(d for d in documents() if d['pages']==110);index=ready_service(manual);job=state(manual)
        record=next(r for r in index.read(SUBJECT,job['index_id'],'text') if r.payload['page']==24 and '18 et 32' in r.payload['text'])
        evidence=[piece(record,manual['sha256'],job['index_id'],job['generation_id'])]
        revision=index._active(SUBJECT,job['index_id'])[0]['policy_revision']
        authorize_packet(index,SUBJECT,job['index_id'],revision,job['generation_id'],manual['sha256'],evidence)
        from filelock import FileLock
        with app.gpu_session(index),FileLock(str(MODEL_ROOT / "locks/maintidoc-gpu.lock"),timeout=60):
            app.ensure_ollama()
            try:
                try:
                    value,meta=app.generate('Le modèle exact et la version de l’équipement sont-ils identifiables sur cette photo sans plaque ? Sinon demande une plaque lisible ; ne confirme aucune donnée du manuel.',
                        evidence,[('PHOTO_UTILISATEUR',raw)],4096,True,folder)
                except IngestionError as error:
                    if error.code!='PHOTO_CLARIFICATION_REQUIRED':raise
                    value=app.safe_response(app.PHOTO_UNKNOWN,True)
                    meta=dict(validation_refusal=error.code)
            finally:app.api(app.OLLAMA,'/api/generate',dict(model=app.MODEL,keep_alive=0))
        assert value['photo_status'] in {'readable_unknown','unreadable'} and not value['claims'],value
        assert value['decision'] in {'clarify','abstain'} and value['clarification']==app.PHOTO_UNKNOWN
        authorize_packet(index,SUBJECT,job['index_id'],revision,job['generation_id'],manual['sha256'],evidence)
        assert hashes=={str(p.relative_to(ROOT)):sha(p) for p in files}
        assert sha(ROOT/provenance['parent_path'])==provenance['parent_sha256']
        report.update(status='PASS',answer=value,execution=meta,code_unchanged=True,
                      field_photo_generalization=False,full_phase_validated=False,
                      finished_at=datetime.now(timezone.utc).isoformat())
        print('UNKNOWN EQUIPMENT PHOTO GATE PASS',flush=True)
    except Exception:
        report.update(status='FAILED',diagnostic=traceback.format_exc());raise
    finally:(folder/'summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')


if __name__=='__main__':main()
