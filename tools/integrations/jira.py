"""Shared Jira Cloud access for release generators."""
from dataclasses import dataclass
from http.client import HTTPException, HTTPSConnection
import json
import os
import re
import ssl
from urllib import error, request
from uuid import UUID

if __package__ == "tools.integrations":
    from ..qe_core.validation import ISSUE_KEY
else:
    from qe_core.validation import ISSUE_KEY


class ReadError(ValueError):
    """Diagnostic safe to display without URL, headers or response content."""


@dataclass(frozen=True)
class Issue:
    summary: str
    status: str | None
    category: str | None


def jira_ssl_context():
    # Keep system and explicitly configured corporate trust stores when available.
    context = ssl.create_default_context()
    if (not context.cert_store_stats()["x509_ca"]
            and not ssl.get_default_verify_paths().capath
            and not os.getenv("SSL_CERT_FILE") and not os.getenv("SSL_CERT_DIR")):
        import certifi
        context.load_verify_locations(cafile=certifi.where())
    return context


class JiraClient:
    """Jira REST operations and typed issue reads for release publishing."""

    def __init__(self, cloud_id: str, token: str, *, read=None):
        if not re.fullmatch(r"[0-9a-fA-F-]{36}", cloud_id) or not token:
            raise ValueError("JIRA_CLOUD_ID and JIRA_API_TOKEN are required for --apply")
        self._prefix = f"/ex/jira/{cloud_id}"
        self.base = "https://api.atlassian.com" + self._prefix
        self._token = token
        self._read = read
        self._connection = None

    def call(self, method: str, path: str, body: dict | None = None) -> dict:
        if not path.startswith("/rest/api/3/"):
            raise ValueError("Unexpected Jira API path")
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = request.Request(
            self.base + path, data=data, method=method,
            headers={"Authorization": f"Bearer {self._token}",
                     "Accept": "application/json", "Content-Type": "application/json"},
        )
        try:
            with request.urlopen(req, timeout=30) as response:
                raw = response.read()
        except error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:500]
            raise RuntimeError(f"Jira {method} {path} failed ({exc.code}): {detail}") from exc
        except error.URLError as exc:
            raise RuntimeError(f"Jira {method} {path} failed: {exc.reason}") from exc
        return json.loads(raw) if raw else {}

    @classmethod
    def from_env(cls, *, read=None):
        token = os.getenv("JIRA_API_TOKEN")
        if not token:
            raise ValueError("Configurare JIRA_API_TOKEN per leggere titoli e stati QA.")
        try:
            cloud = UUID(os.getenv("JIRA_CLOUD_ID", ""))
        except ValueError:
            raise ValueError("Configurare JIRA_CLOUD_ID valido.") from None
        return cls(str(cloud), token, read=read)

    def close(self):
        if self._connection is not None:
            self._connection.close()

    def _get_issue_fields(self, path):
        # SDP supplies a proxy-aware reader. Checklist reuses one TLS connection.
        if self._read is not None:
            return self._read(self.base + path, self._token)
        if self._connection is None:
            self._connection = HTTPSConnection("api.atlassian.com", timeout=30, context=jira_ssl_context())
        self._connection.request("GET", self._prefix + path, headers={"Authorization": f"Bearer {self._token}"})
        response = self._connection.getresponse()
        if response.status != 200:
            raise ReadError(f"HTTP {response.status}")
        return json.load(response)

    def get_issue(self, key, *, include_status=False):
        if not isinstance(key, str) or not ISSUE_KEY.fullmatch(key):
            raise ReadError("Chiave Jira non valida.")
        fields = "summary,status" if include_status else "summary"
        try:
            data = self._get_issue_fields(f"/rest/api/3/issue/{key}?fields={fields}")
        except ReadError:
            raise
        except (OSError, ValueError, HTTPException):
            raise ReadError("connessione o risposta non valida.") from None
        values = data.get("fields") if isinstance(data, dict) else None
        if not isinstance(values, dict):
            raise ReadError("risposta non valida.")
        title = values.get("summary")
        status = values.get("status")
        name = status.get("name") if isinstance(status, dict) else None
        category = status.get("statusCategory") if isinstance(status, dict) else None
        return Issue(title.strip() if isinstance(title, str) else "",
                     name if isinstance(name, str) and name.strip() else None,
                     category.get("key") if isinstance(category, dict) else None)
