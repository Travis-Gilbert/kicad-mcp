from __future__ import annotations

import os
import time
from typing import Any

import httpx

TOKEN_URL = "https://identity.nexar.com/connect/token"
GRAPHQL_URL = "https://api.nexar.com/graphql"


class NexarClient:
    def __init__(self):
        self.client_id = os.getenv("NEXAR_CLIENT_ID")
        self.client_secret = os.getenv("NEXAR_CLIENT_SECRET")
        if not (self.client_id and self.client_secret):
            raise RuntimeError("NEXAR_CLIENT_ID and NEXAR_CLIENT_SECRET required")
        self._token: str | None = None
        self._token_expiry: float = 0.0

    def _get_token(self) -> str:
        if self._token and time.time() < self._token_expiry - 30:
            return self._token
        resp = httpx.post(
            TOKEN_URL,
            data={
                "grant_type": "client_credentials",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "scope": "supply.domain",
            },
            timeout=15,
        )
        try:
            resp.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise RuntimeError(
                f"Nexar token request failed ({resp.status_code}): {resp.text[:200]}"
            ) from exc
        body = resp.json()
        self._token = body["access_token"]
        self._token_expiry = time.time() + body["expires_in"]
        return self._token

    def query(self, q: str, variables: dict | None = None) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self._get_token()}"}
        resp = httpx.post(
            GRAPHQL_URL,
            json={"query": q, "variables": variables or {}},
            headers=headers,
            timeout=30,
        )
        try:
            resp.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise RuntimeError(
                f"Nexar query failed ({resp.status_code}): {resp.text[:200]}"
            ) from exc
        body = resp.json()
        if "errors" in body:
            raise RuntimeError(f"Nexar error: {body['errors']}")
        return body["data"]


_singleton: NexarClient | None = None


def get_client() -> NexarClient:
    """Module-level singleton. Token cache only survives if we reuse the client."""
    global _singleton
    if _singleton is None:
        _singleton = NexarClient()
    return _singleton


def reset_client_for_testing() -> None:
    """Drop the cached singleton; test harnesses call this after mutating env."""
    global _singleton
    _singleton = None
