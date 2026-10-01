from unittest.mock import patch

import pytest

from src.core.config import settings
from src.services.auth_service import verify_google_id_token


def test_google_requires_configured_audience(monkeypatch):
    monkeypatch.setattr(settings, 'GOOGLE_CLIENT_ID', '')
    with patch('google.oauth2.id_token.verify_oauth2_token') as verify:
        assert verify_google_id_token('token') is None
        verify.assert_not_called()


def test_google_passes_audience_to_verifier(monkeypatch):
    monkeypatch.setattr(settings, 'GOOGLE_CLIENT_ID', 'app-client-id')
    with patch('google.oauth2.id_token.verify_oauth2_token', return_value={
        'sub': 'google-user', 'email': 'user@example.com', 'email_verified': True,
    }) as verify:
        assert verify_google_id_token('token')['sub'] == 'google-user'
        assert verify.call_args.args[2] == 'app-client-id'


@pytest.mark.parametrize('claims', [
    {'sub': 'user', 'email_verified': False},
    {'sub': 'user'},
    {'email_verified': True},
])
def test_google_rejects_unverified_identity(monkeypatch, claims):
    monkeypatch.setattr(settings, 'GOOGLE_CLIENT_ID', 'app-client-id')
    with patch('google.oauth2.id_token.verify_oauth2_token', return_value=claims):
        assert verify_google_id_token('token') is None


def test_google_rejects_invalid_audience(monkeypatch):
    monkeypatch.setattr(settings, 'GOOGLE_CLIENT_ID', 'app-client-id')
    with patch('google.oauth2.id_token.verify_oauth2_token', side_effect=ValueError('Wrong audience')):
        assert verify_google_id_token('token') is None
