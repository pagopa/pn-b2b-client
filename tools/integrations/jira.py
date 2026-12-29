"""Read-only Jira issue access for release publishing."""
from dataclasses import dataclass
from http.client import HTTPException, HTTPSConnection
import json
import os
import ssl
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


class JiraReader:
    """One reader per release. Accept an existing JSON transport for proxy-aware callers."""

    def __init__(self, read=None):
        self._token = os.getenv("JIRA_API_TOKEN")
        if not self._token:
            raise ValueError("Configurare JIRA_API_TOKEN per leggere titoli e stati QA.")
        try:
            self._cloud = UUID(os.getenv("JIRA_CLOUD_ID", ""))
        except ValueError:
            raise ValueError("Configurare JIRA_CLOUD_ID valido.") from None
        self._read = read
        self._connection = None

    def close(self):
        if self._connection is not None:
            self._connection.close()

    def _get(self, path):
        if self._read is not None:
            return self._read("https://api.atlassian.com" + path, self._token)
        if self._connection is None:
            self._connection = HTTPSConnection("api.atlassian.com", timeout=30, context=jira_ssl_context())
        self._connection.request("GET", path, headers={"Authorization": f"Bearer {self._token}"})
        response = self._connection.getresponse()
        if response.status != 200:
            raise ReadError(f"HTTP {response.status}")
        return json.load(response)

    def issue(self, key, *, include_status=False):
        if not isinstance(key, str) or not ISSUE_KEY.fullmatch(key):
            raise ReadError("Chiave Jira non valida.")
        fields = "summary,status" if include_status else "summary"
        try:
            data = self._get(f"/ex/jira/{self._cloud}/rest/api/3/issue/{key}?fields={fields}")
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
