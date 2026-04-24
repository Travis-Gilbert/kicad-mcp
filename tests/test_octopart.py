import os
import pytest
from src.lib.octopart import NexarClient


def test_requires_creds(monkeypatch):
    monkeypatch.delenv("NEXAR_CLIENT_ID", raising=False)
    monkeypatch.delenv("NEXAR_CLIENT_SECRET", raising=False)
    with pytest.raises(RuntimeError):
        NexarClient()


@pytest.mark.skipif(
    not (os.getenv("NEXAR_CLIENT_ID") and os.getenv("NEXAR_CLIENT_SECRET")),
    reason="Nexar creds required for live test",
)
def test_token_refresh():
    c = NexarClient()
    t1 = c._get_token()
    assert t1
