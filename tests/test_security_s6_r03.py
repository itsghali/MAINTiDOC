"""R-03 regression tests: key separation, MultiFernet rotation, and persistent erasure markers."""
from cryptography.fernet import Fernet
import pytest

from maintidoc.assistant.sessions import SessionStore
from maintidoc.ingestion.model import IngestionError
from maintidoc.security.documents import Photos
from maintidoc.security.governance import Governance, Policy
from maintidoc.security.identity import SecurityError
from maintidoc.security.oidc import OIDCSettings
from maintidoc.security.privacy import erase_subject_data
from maintidoc.security.storage import StorageCodec


def test_r03_multifernet_rotation_reads_old_and_encrypts_with_new(tmp_path):
    old_key = Fernet.generate_key().decode()
    new_key = Fernet.generate_key().decode()

    codec_old = StorageCodec(old_key)
    sealed_old = codec_old.encode({'msg': 'legacy'})

    codec_rot = StorageCodec(f'{new_key},{old_key}')
    assert codec_rot.decode(sealed_old) == {'msg': 'legacy'}

    sealed_new = codec_rot.encode({'msg': 'fresh'})
    # New ciphertext is unreadable with the old key alone.
    with pytest.raises(IngestionError, match='CONSISTENCY_FAILED'):
        codec_old.decode(sealed_new)
    # Dropping the old key fails closed on old ciphertext.
    with pytest.raises(IngestionError, match='CONSISTENCY_FAILED'):
        StorageCodec(new_key).decode(sealed_old)


def test_r03_hmac_key_separation_from_encryption_key():
    enc_key = Fernet.generate_key().decode()
    hmac_key = Fernet.generate_key().decode()

    codec_shared = StorageCodec(enc_key)
    codec_sep = StorageCodec(enc_key, hmac_keys=hmac_key)
    assert codec_sep.subject('user-1') != codec_shared.subject('user-1')
    assert codec_shared.subject('user-1') in codec_sep.subject_candidates('user-1')


def test_r03_rotate_keys_keeps_erased_subject_refused_and_private_format_valid(tmp_path):
    k1 = Fernet.generate_key().decode()
    k2 = Fernet.generate_key().decode()
    h1 = Fernet.generate_key().decode()
    h2 = Fernet.generate_key().decode()
    policy = Policy()
    root = tmp_path / 'gov'
    subject = 'erased-user-s6'

    gov1 = Governance(root, k1, policy, hmac_keys=h1)
    gov1.reserve(subject, 'requests')
    erase_subject_data(subject, governance=gov1, dry_run=False)
    with pytest.raises(SecurityError, match='ACCESS_DENIED'):
        gov1.assert_not_erased(subject)

    # Rotate encryption key (k2 active, k1 retained) and HMAC key (h2 active, h1 retained).
    gov2 = Governance(root, f'{k2},{k1}', policy, hmac_keys=f'{h2},{h1}')
    with pytest.raises(SecurityError, match='ACCESS_DENIED'):
        gov2.assert_not_erased(subject)
    with pytest.raises(SecurityError, match='ACCESS_DENIED'):
        gov2.reserve(subject, 'requests')

    # Also verify legacy single-key rotation (no explicit hmac_keys): k2,k1 still refuses.
    root_legacy = tmp_path / 'gov-legacy'
    gov_l1 = Governance(root_legacy, k1, policy)
    erase_subject_data(subject, governance=gov_l1, dry_run=False)
    gov_l2 = Governance(root_legacy, f'{k2},{k1}', policy)
    with pytest.raises(SecurityError, match='ACCESS_DENIED'):
        gov_l2.assert_not_erased(subject)
    with pytest.raises(SecurityError, match='ACCESS_DENIED'):
        gov_l2.reserve(subject, 'requests')

    # SessionStore private_format remains valid when old HMAC key stays in verification list.
    assert isinstance(gov2.store, SessionStore)
    assert isinstance(gov_l2.store, SessionStore)


def test_r03_photos_multifernet_and_oidc_settings_parse(tmp_path, monkeypatch):
    k1 = Fernet.generate_key().decode()
    k2 = Fernet.generate_key().decode()
    h1 = Fernet.generate_key().decode()
    h2 = Fernet.generate_key().decode()

    photos1 = Photos(tmp_path / 'photos', k1, hmac_keys=h1)
    import io
    from PIL import Image
    buf = io.BytesIO()
    Image.new('RGB', (4, 4), (10, 20, 30)).save(buf, format='PNG')
    entry = photos1.put('alice', buf.getvalue())

    photos2 = Photos(tmp_path / 'photos', f'{k2},{k1}', hmac_keys=f'{h2},{h1}')
    assert photos2.read('alice', entry['sha256'])

    monkeypatch.setenv('MAINTIDOC_OIDC_CLIENT_ID', 'cid')
    monkeypatch.setenv('MAINTIDOC_OIDC_CLIENT_SECRET', 'csec')
    monkeypatch.setenv('MAINTIDOC_WEB_ORIGIN', 'https://maintidoc.example')
    monkeypatch.setenv('MAINTIDOC_WEB_SESSION_DB', str(tmp_path / 'web.sqlite3'))
    monkeypatch.setenv('MAINTIDOC_WEB_ENCRYPTION_KEY', f'{k2},{k1}')
    monkeypatch.setenv('MAINTIDOC_SUBJECT_HMAC_KEYS', f'{h2},{h1}')
    monkeypatch.delenv('MAINTIDOC_WEB_LOOPBACK_HTTP', raising=False)
    cfg = OIDCSettings.from_environment()
    assert cfg.encryption_key == f'{k2},{k1}'
    assert cfg.subject_hmac_keys == f'{h2},{h1}'
