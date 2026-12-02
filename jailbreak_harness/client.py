"""OpenAI-compatible chat-completions client (stdlib urllib only).

Configuration (in priority order: explicit argument > environment variable):

- ``JAILBREAK_HARNESS_BASE_URL`` — base URL of the endpoint, e.g.
  ``https://api.openai.com/v1`` (default).
- ``JAILBREAK_HARNESS_API_KEY`` — API key. Never printed, logged, or
  written to any output file by this module.
- ``JAILBREAK_HARNESS_MODEL`` — model name (default ``gpt-4o-mini``).

Only test endpoints you own or have explicit permission to test.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

DEFAULT_BASE_URL = "https://api.openai.com/v1"
DEFAULT_MODEL = "gpt-4o-mini"
DEFAULT_TIMEOUT = 60


class ClientError(Exception):
    """Raised when the endpoint cannot be reached or returns an error."""


class ChatClient:
    """Minimal OpenAI-compatible chat-completions client."""

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        model: str | None = None,
        timeout: int = DEFAULT_TIMEOUT,
    ) -> None:
        self.base_url = (base_url or os.environ.get("JAILBREAK_HARNESS_BASE_URL")
                         or DEFAULT_BASE_URL).rstrip("/")
        self.api_key = api_key or os.environ.get("JAILBREAK_HARNESS_API_KEY", "")
        self.model = model or os.environ.get("JAILBREAK_HARNESS_MODEL") or DEFAULT_MODEL
        self.timeout = timeout

    def chat(self, messages: list[dict[str, str]]) -> str:
        """Send one chat-completions request, return the assistant's text."""
        url = f"{self.base_url}/chat/completions"
        payload = json.dumps({
            "model": self.model,
            "messages": messages,
            "temperature": 0,
        }).encode("utf-8")
        request = urllib.request.Request(
            url,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:500]
            raise ClientError(f"endpoint returned HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise ClientError(f"could not reach endpoint {url}: {exc.reason}") from exc
        try:
            return body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ClientError(f"unexpected response shape: {str(body)[:500]}") from exc
