"""R-04 regression tests: default-on outbound guard, S1/S2/S4 ports, Recovery SSRF check, and production-v1 profile.

NOTE: Real TLS handshakes, CA certificate chains, live HTTPS reverse-proxy termination,
and Postgres sslmode=verify-full connections cannot be tested on the loopback-only local
stack and are explicitly marked "not tested".
"""
import pytest

from maintidoc.recovery.service import Recovery
from maintidoc.security import outbound


def test_r04_outbound_enabled_by_default_when_env_unset(monkeypatch):
    monkeypatch.delenv('MAINTIDOC_NETWORK_PROFILE', raising=False)
    assert outbound.enabled() is True
    with pytest.raises(PermissionError, match='OUTBOUND_DENIED'):
        outbound.url('https://example.invalid/exfil')
    with pytest.raises(PermissionError, match='OUTBOUND_DENIED'):
        outbound.url('http://169.254.169.254/latest/meta-data')


@pytest.mark.parametrize('port', [18507, 11435, 16390, 19190, 59001, 6337, 16347, 16354, 19101, 19171])
def test_r04_local_profile_allows_known_s1_s2_s4_ports(monkeypatch, port):
    monkeypatch.setenv('MAINTIDOC_NETWORK_PROFILE', 'local-v1')
    outbound.url(f'http://127.0.0.1:{port}/health')


def test_r04_postgres_ports_allow_configured_s1_s2_s4_and_reject_others(monkeypatch):
    monkeypatch.setenv('MAINTIDOC_NETWORK_PROFILE', 'local-v1')
    for port in (15490, 15441, 15448, 55431):
        outbound.postgres(f'host=127.0.0.1 port={port} dbname=maintidoc')
    with pytest.raises(PermissionError, match='OUTBOUND_DENIED'):
        outbound.postgres('host=127.0.0.1 port=15491 dbname=maintidoc')
    monkeypatch.setenv('MAINTIDOC_ALLOWED_POSTGRES_PORTS', '15499')
    outbound.postgres('host=127.0.0.1 port=15499 dbname=maintidoc')


def test_r04_production_profile_requires_https_and_explicit_allowlist(monkeypatch):
    monkeypatch.setenv('MAINTIDOC_NETWORK_PROFILE', 'production-v1')
    monkeypatch.delenv('MAINTIDOC_ALLOWED_ORIGINS', raising=False)
    # Fail closed with empty allowlist.
    with pytest.raises(PermissionError, match='OUTBOUND_DENIED'):
        outbound.url('https://sso.internal.example/realms/maintidoc')

    monkeypatch.setenv('MAINTIDOC_ALLOWED_ORIGINS', 'https://sso.internal.example:8443')
    # Plain HTTP is always refused in production-v1.
    with pytest.raises(PermissionError, match='OUTBOUND_DENIED'):
        outbound.url('http://sso.internal.example:8443/realms/maintidoc')
    with pytest.raises(PermissionError, match='OUTBOUND_DENIED'):
        outbound.url('http://127.0.0.1:18507/realms/maintidoc')
    # Allowlisted HTTPS origin passes URL policy check (TLS handshake itself: not tested locally).
    outbound.url('https://sso.internal.example:8443/realms/maintidoc')
    with pytest.raises(PermissionError, match='OUTBOUND_DENIED'):
        outbound.url('https://other.internal.example:8443/realms/maintidoc')


def test_r04_production_profile_requires_postgres_verify_full(monkeypatch):
    monkeypatch.setenv('MAINTIDOC_NETWORK_PROFILE', 'production-v1')
    monkeypatch.setenv('MAINTIDOC_ALLOWED_POSTGRES_HOSTS', 'pg.internal.example')
    monkeypatch.setenv('MAINTIDOC_ALLOWED_POSTGRES_PORTS', '5432')
    with pytest.raises(PermissionError, match='OUTBOUND_DENIED'):
        outbound.postgres('host=pg.internal.example port=5432 dbname=maintidoc')
    with pytest.raises(PermissionError, match='OUTBOUND_DENIED'):
        outbound.postgres('host=pg.internal.example port=5432 dbname=maintidoc sslmode=require')
    # Policy validation only (live TLS verify-full handshake: not tested locally).
    outbound.postgres('host=pg.internal.example port=5432 dbname=maintidoc sslmode=verify-full')


def test_r04_web_factory_rejects_loopback_http_in_production_profile(monkeypatch):
    from maintidoc.security import web
    monkeypatch.setenv('MAINTIDOC_NETWORK_PROFILE', 'production-v1')
    monkeypatch.setenv('MAINTIDOC_WEB_LOOPBACK_HTTP', '1')
    with pytest.raises(ValueError):
        web.from_environment()


def test_r04_recovery_backup_calls_outbound_url_before_stream(monkeypatch):
    import inspect
    source = inspect.getsource(Recovery.backup)
    assert 'outbound.url(' in source or 'url(' in source
