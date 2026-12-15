"""Generate a local release checklist from a Release as Code manifest."""
import argparse
from dataclasses import dataclass
from datetime import date
from pathlib import Path
import re
import sys
import ssl
import os
import json
from http.client import HTTPSConnection, HTTPException
from uuid import UUID

import yaml

STANDARD = ("NRT TA STANDARD", "NRT TM STANDARD")


@dataclass(frozen=True)
class Check:
    environment: str
    strategy: str
    items: tuple[str, ...]

    @property
    def key(self):
        parts = [self.environment]
        if self.strategy not in STANDARD:
            parts.append(self.items[0])
        return "::".join([*parts, self.strategy.replace(" ", "_")])


@dataclass(frozen=True)
class Gate:
    environment: str
    validation_start: date | None
    checks: tuple[Check, ...]


def build_gates(release):
    delivery = release.get("delivery")
    if not isinstance(delivery, dict) or not {"dev", "prod"} <= delivery.keys():
        raise ValueError("Specificare dev e prod in delivery, anche senza data")
    keys = list(delivery)
    environments = keys[keys.index("dev") + 1:keys.index("prod")]
    if not environments:
        raise ValueError("Nessun Quality Gate tra dev e prod")
    items = release.get("work-items")
    if not isinstance(items, list) or not items:
        raise ValueError("Elenco work-items assente o vuoto")

    shared = {strategy: {} for strategy in STANDARD}
    dedicated = {}
    for item in items:
        key = item.get("id")
        if not isinstance(key, str) or not re.fullmatch(r"[A-Z][A-Z0-9]*-\d+", key):
            raise ValueError(f"Work item non valido: {key}")
        strategies = item.get("strategies")
        if not isinstance(strategies, list) or not strategies:
            raise ValueError(f"{key}: indicare almeno una strategia")
        for value in strategies:
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{key}: strategia non valida")
            strategy = " ".join(value.upper().split())
            if strategy in shared:
                shared[strategy][key] = None
            else:
                dedicated[key, strategy] = None

    rows = [(s, tuple(ids)) for s, ids in shared.items() if ids]
    rows.extend((s, (key,)) for key, s in dedicated)
    gates = []
    for env in environments:
        when = delivery[env]
        checks = tuple(Check(env, strategy, ids) for strategy, ids in rows)
        gates.append(Gate(env, date.fromisoformat(str(when)) if when else None, checks))
    return gates


def jira_ssl_context():
    # Keep system and explicitly configured corporate trust stores when available.
    context = ssl.create_default_context()
    if (not context.cert_store_stats()["x509_ca"]
            and not ssl.get_default_verify_paths().capath
            and not os.getenv("SSL_CERT_FILE") and not os.getenv("SSL_CERT_DIR")):
        import certifi
        context.load_verify_locations(cafile=certifi.where())
    return context


def resolve_titles(items, local=None, jira=False):
    titles = {}
    for item in items:
        key = item["id"]
        title = (item.get("title") or "").strip()
        if title:
            titles[key] = title
        else:
            titles.setdefault(key, ((local or {}).get(key) or "").strip())

    missing = [key for key, title in titles.items() if not title]
    if jira and missing:
        token = os.environ.get("JIRA_API_TOKEN")
        if not token or not os.environ.get("JIRA_CLOUD_ID"):
            raise ValueError("Configurare JIRA_API_TOKEN e JIRA_CLOUD_ID")
        cloud = UUID(os.environ["JIRA_CLOUD_ID"])
        conn = HTTPSConnection("api.atlassian.com", timeout=30, context=jira_ssl_context())
        try:
            for key in missing:
                path = f"/ex/jira/{cloud}/rest/api/3/issue/{key}?fields=summary"
                conn.request("GET", path, headers={"Authorization": f"Bearer {token}"})
                response = conn.getresponse()
                if response.status != 200:
                    raise ValueError(f"{key}: Jira HTTP {response.status}")
                titles[key] = (json.load(response)["fields"]["summary"] or "").strip()
        finally:
            conn.close()
    return titles


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--output", type=Path)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--titles", type=Path, help="Mappa YAML tra chiavi Jira e titoli")
    source.add_argument("--jira", action="store_true", help="Recupera i titoli mancanti da Jira")
    args = parser.parse_args()
    try:
        release = yaml.safe_load(args.manifest.read_text(encoding="utf-8"))["release"]
        gates = build_gates(release)
        local = yaml.safe_load(args.titles.read_text(encoding="utf-8")) if args.titles else {}
        if not isinstance(local, dict):
            raise ValueError("Il file dei titoli deve essere una mappa YAML")
        titles = resolve_titles(release["work-items"], local, args.jira)
        missing = [key for key, title in titles.items() if not title]
        if missing:
            print("Titoli mancanti: " + ", ".join(missing), file=sys.stderr)
        product, version = release["product"], release["version"]
        output = args.output or Path("target/checklist") / f"{product}-{version}-QA-Checklist.pdf"
        if output.suffix.lower() != ".pdf":
            raise ValueError("Indicare un file PDF")
        from checklist_pdf import render
        output.parent.mkdir(parents=True, exist_ok=True)
        render(product, version, gates, output, titles)
        for gate in gates:
            print(f"{gate.environment}: {len(gate.checks)} verifiche")
        print(output.resolve())
    except (HTTPException, OSError, ValueError, KeyError, TypeError, AttributeError, yaml.YAMLError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
