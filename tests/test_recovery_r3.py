"""R3: connection reuse cannot become authority-response caching."""

from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import httpx
import pytest

from maintidoc.security.identity import SecurityError
from maintidoc.security.oidc import Keycloak


def test_keycloak_reuses_transport_but_introspects_each_time(monkeypatch):
    monkeypatch.setenv('MAINTIDOC_NETWORK_PROFILE', 'local-v1')
    original_client = httpx.Client
    created = []
    requests = []
    active = True

    def respond(request):
        requests.append(request)
        assert request.url.path.endswith('/protocol/openid-connect/token/introspect')
        return httpx.Response(200, json={'active': active})

    def factory(**kwargs):
        assert kwargs['trust_env'] is False
        assert kwargs['follow_redirects'] is False
        assert kwargs['timeout'] == 5
        client = original_client(transport=httpx.MockTransport(respond), **kwargs)
        created.append(client)
        return client

    monkeypatch.setattr('maintidoc.security.oidc.httpx.Client', factory)
    provider = Keycloak(SimpleNamespace(issuer='http://127.0.0.1:18507'),
                        SimpleNamespace(client_id='fixture', client_secret='private', ca_file=None))
    try:
        provider.active('token')
        active = False
        with pytest.raises(SecurityError, match='AUTHENTICATION_REQUIRED'):
            provider.active('token')
        assert len(created) == 1
        assert len(requests) == 2
        assert all(request.method == 'POST' for request in requests)
    finally:
        if provider._client is not None:
            provider._client.close()


def test_keycloak_transport_initialization_is_single_under_parallel_calls(monkeypatch):
    monkeypatch.setenv('MAINTIDOC_NETWORK_PROFILE', 'local-v1')
    original_client = httpx.Client
    created = []

    def factory(**kwargs):
        client = original_client(transport=httpx.MockTransport(
            lambda request: httpx.Response(200, json={'active': True})), **kwargs)
        created.append(client)
        return client

    monkeypatch.setattr('maintidoc.security.oidc.httpx.Client', factory)
    provider = Keycloak(SimpleNamespace(issuer='http://127.0.0.1:18507'),
                        SimpleNamespace(client_id='fixture', client_secret='private', ca_file=None))
    try:
        with ThreadPoolExecutor(max_workers=12) as pool:
            assert list(pool.map(provider.active, ['token'] * 24)) == [None] * 24
        assert len(created) == 1
        with pytest.raises(SecurityError, match='AUTHORITY_UNAVAILABLE'):
            provider.call('unapproved-path')
    finally:
        if provider._client is not None:
            provider._client.close()
