"""P5-S5 end-to-end privacy & compliance demonstration on fictional data."""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import time

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
import jwt
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))

from maintidoc.observability import Config, Observer, pseudonymize_subject, span, use_observer
from maintidoc.security.api import create_app
from maintidoc.security.documents import Photos
from maintidoc.security.governance import Governance, Policy
from maintidoc.security.identity import Settings
from maintidoc.security.oidc import OIDCSettings, WebSessions
from maintidoc.security.privacy import export_subject_data, purge_runtime


def _png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new('RGB', (16, 16), color=(10, 90, 140)).save(buf, format='PNG')
    return buf.getvalue()


def main() -> int:
    out_dir = ROOT / 'data/phase5/s5'
    out_dir.mkdir(parents=True, exist_ok=True)
    hmac_key = 'p5s5-demo-hmac-key'

    with tempfile.TemporaryDirectory(prefix='maintidoc-p5s5-demo-') as tmp:
        tmp_path = Path(tmp)
        key = Fernet.generate_key().decode()
        private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        public_jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(private_key.public_key()))
        public_jwk.update({'kid': 'p5s5-kid', 'use': 'sig', 'alg': 'RS256'})

        jwks_file = tmp_path / 'jwks.json'
        jwks_file.write_text(json.dumps({'keys': [public_jwk]}), encoding='utf-8')
        authority_file = tmp_path / 'authority.json'
        authority_file.write_text(
            json.dumps(
                {
                    'revision': 1,
                    'subjects': {
                        'fictional_tech_01': {
                            'active': True,
                            'roles': ['technicien'],
                            'groups': ['honeywell_a'],
                            'maintenance_user': 'fictional_tech_01',
                            'tokens_valid_after': 0,
                            'revoked_jti': [],
                        },
                        'fictional_admin_01': {
                            'active': True,
                            'roles': ['responsable_maintenance'],
                            'groups': ['honeywell_a'],
                            'maintenance_user': 'fictional_admin_01',
                            'tokens_valid_after': 0,
                            'revoked_jti': [],
                        },
                    },
                }
            ),
            encoding='utf-8',
        )

        settings = Settings(
            issuer='http://127.0.0.1:18507/realms/maintidoc',
            audience='maintidoc-api',
            jwks_file=jwks_file,
            authority_file=authority_file,
            maintenance_database=tmp_path / 'mcp.sqlite3',
            allow_loopback_http=True,
        )
        oidc_cfg = OIDCSettings(
            client_id='maintidoc-web',
            client_secret='fictional-secret',
            origin='http://127.0.0.1:18506',
            database=tmp_path / 'web_sessions.sqlite',
            encryption_key=key,
            secure_cookie=False,
        )

        class FakeProvider:
            def refresh_keys(self):
                return None

            def active(self, token):
                return None

            def call(self, endpoint, *, form=None):
                return {}

        sessions = WebSessions(settings, oidc_cfg, provider=FakeProvider())
        gov = Governance(tmp_path / 'governance', key, Policy(retention_seconds=3600, audit_seconds=86400))
        photos = Photos(gov.root, key, retention=3600)

        # 1. Populate fictional runtime data + expired record + protected archive.
        with gov.store.start('fictional_tech_01', 'c' * 64, 'demo-stamp') as handle:
            handle.charge(0, 0, 'model', 'gen', 1)
            handle.finish({
                'corpus_sources': [],
                'source_sha256': 'c' * 64,
                'question': 'Verification vanne fictive ?',
                'answer': {
                    'decision': 'clarify',
                    'claims': [],
                    'observations': [],
                    'hypotheses': [],
                    'clarification': 'Preciser le modele.',
                    'photo_status': 'not_provided',
                },
                'evidence': [],
                'elapsed_seconds': 0.1,
                'execution': {'budget': {'model': 1, 'mcp': 0}, 'runtime_stamp': 'demo-stamp'},
                'orchestration': {'status': 'complete', 'ticket_draft': {}, 'draft_revision': 0, 'model_calls': 1, 'mcp_calls': 0},
            })
        photos.put('fictional_tech_01', _png_bytes())
        gov.audit('fictional_tech_01', 'question', 200)
        with sessions.db(write=True) as conn:
            conn.execute(
                'INSERT INTO web_sessions VALUES (?, ?, ?)',
                ('fp-expired-demo', sessions.pack({'subject': 'fictional_tech_01', 'policy_stamp': 's', 'csrf': 'c'}), 1),
            )
            conn.execute(
                'INSERT INTO web_sessions VALUES (?, ?, ?)',
                ('fp-active-demo', sessions.pack({'subject': 'fictional_tech_01', 'policy_stamp': 's', 'csrf': 'c'}), int(time.time()) + 3600),
            )

        protected_dir = tmp_path / 'data/phase5/s4'
        protected_dir.mkdir(parents=True)
        protected_proof = protected_dir / 'review.json'
        protected_proof.write_text('{"historical":true}\n', encoding='utf-8')

        # 2. Retention purge dry-run vs execute + protected archive preservation.
        purge_dry = purge_runtime(governance=gov, photos=photos, sessions=sessions, dry_run=True)
        purge_exec = purge_runtime(governance=gov, photos=photos, sessions=sessions, dry_run=False)
        purge_protected = purge_runtime(observability_dir=protected_dir, dry_run=False)

        # 3. Log & trace pseudonymization + mode=off check.
        off_dir = tmp_path / 'obs_off'
        off_obs = Observer(Config(mode='off', directory=off_dir, hmac_key=hmac_key))
        with use_observer(off_obs):
            with span('request.documentary') as s:
                s.subject('fictional_tech_01')
                s.count(model_calls=1)

        local_dir = tmp_path / 'obs_local'
        local_obs = Observer(Config(mode='local', directory=local_dir, hmac_key=hmac_key))
        with use_observer(local_obs):
            with span('request.documentary') as s:
                s.subject('fictional_tech_01')
                s.count(model_calls=1)
        trace_files = list(local_dir.glob('traces-*.jsonl'))
        trace_text = trace_files[0].read_text(encoding='utf-8') if trace_files else ''

        # 4. DSAR export -> erasure -> post-erasure access refusal.
        exported = export_subject_data(
            'fictional_tech_01', governance=gov, photos=photos, sessions=sessions, authority_file=authority_file
        )
        app = create_app(
            settings,
            sessions=sessions,
            governance=gov,
            photos=photos,
            privacy_admins=('fictional_admin_01',),
        )
        client = TestClient(app)

        now = int(time.time())
        tech_tok = jwt.encode(
            {
                'iss': settings.issuer,
                'aud': settings.audience,
                'sub': 'fictional_tech_01',
                'groups': ['honeywell_a'],
                'realm_access': {'roles': ['technicien']},
                'iat': now,
                'exp': now + 180,
                'jti': 'jti-t1',
            },
            private_key,
            algorithm='RS256',
            headers={'kid': 'p5s5-kid'},
        )
        adm_tok = jwt.encode(
            {
                'iss': settings.issuer,
                'aud': settings.audience,
                'sub': 'fictional_admin_01',
                'groups': ['honeywell_a'],
                'realm_access': {'roles': ['responsable_maintenance']},
                'iat': now,
                'exp': now + 180,
                'jti': 'jti-a1',
            },
            private_key,
            algorithm='RS256',
            headers={'kid': 'p5s5-kid'},
        )

        before_status = client.get('/api/v1/me', headers={'Authorization': f'Bearer {tech_tok}'}).status_code
        non_admin_dsar = client.get(
            '/api/v1/admin/privacy/export/fictional_tech_01', headers={'Authorization': f'Bearer {tech_tok}'}
        ).status_code
        erase_resp = client.post(
            '/api/v1/admin/privacy/erase/fictional_tech_01?execute=true',
            headers={'Authorization': f'Bearer {adm_tok}'},
        )
        after_status = client.get('/api/v1/me', headers={'Authorization': f'Bearer {tech_tok}'}).status_code

        review = {
            'sprint': 'P5-S5',
            'mode': 'FICTIONAL_TEST_ONLY',
            'checks': {
                'purge_dry_run_deleted_zero': sum(v['deleted'] for v in purge_dry['surfaces'].values()) == 0,
                'purge_execute_deleted_expired_web': purge_exec['surfaces']['web_sessions']['deleted'] == 1,
                'protected_evidence_preserved': protected_proof.exists() and purge_protected['surfaces']['observability_files']['protected_skipped'] == 1,
                'observability_off_writes_nothing': not off_dir.exists() or len(list(off_dir.iterdir())) == 0,
                'observability_local_pseudonymized': pseudonymize_subject('fictional_tech_01', hmac_key) in trace_text and 'fictional_tech_01' not in trace_text,
                'dsar_export_complete': len(exported['documentary_sessions']) == 1 and len(exported['uploaded_photos']) == 1 and len(exported['web_sessions']) == 1,
                'non_admin_dsar_refused_403': non_admin_dsar == 403,
                'before_erasure_200': before_status == 200,
                'erase_endpoint_200': erase_resp.status_code == 200,
                'after_erasure_refused_403': after_status == 403,
            },
            'purge_dry_run': purge_dry,
            'purge_execute': purge_exec,
            'erasure_summary': erase_resp.json(),
        }
        assert all(review['checks'].values()), f'Failed S5 checks: {review["checks"]}'

    review_path = out_dir / 'review.json'
    review_bytes = (json.dumps(review, indent=2, ensure_ascii=False) + '\n').encode('utf-8')
    review_path.write_bytes(review_bytes)
    print(f'Wrote {review_path} (sha256={hashlib.sha256(review_bytes).hexdigest()})')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
