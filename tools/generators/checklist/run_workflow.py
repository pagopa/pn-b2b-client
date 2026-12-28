"""Generate Checklist. The scheduled publication policy is independent of SDP."""
from http.client import HTTPException
import os
from pathlib import Path
import re
import sys

import yaml
from lxml.etree import XMLSyntaxError

from .checklist_generator import build_gates, resolve_titles
from .storage import reconcile
from ...qe_core.manifest import ManifestLoader
from ..sdp.sdp_generator import validate, STATES

# SDP's standalone REST client imports check_confluence from its own directory.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sdp"))
try:
    from confluence import Client, identifier
finally:
    sys.path.pop(0)

FOLDERS = {"INTEROP": "1595572264", "SEND": "1391984859"}


def publish(release, client, dry_run=True):
    if release["status"] not in ("in-progress", "execution"):
        return f'{release["status"]}: perimetro invariato'
    frozen = release["status"] == "execution"
    gates = () if frozen else build_gates(release)
    titles = {} if frozen else resolve_titles(release["work-items"])
    if not all(titles.values()):
        raise ValueError("Titoli Jira incompleti")
    folder = FOLDERS[release["product"]]
    title = f'{release["version"]} {release["product"]} - QA Checklist'
    parent = client.call("GET", f"/folders/{folder}")
    if str(parent.get("id")) != folder:
        raise ValueError("Cartella non riconosciuta")
    space = identifier(parent.get("spaceId"))
    matches = [p for p in client.pages(space, title) if p["title"] == title]
    if len(matches) > 1:
        raise ValueError("Titolo non univoco")
    payload = {"title": title, "status": "current"}
    body = None
    if matches:
        page_id = identifier(matches[0]["id"])
        path = f"/pages/{page_id}"
        page = client.call("GET", path + "?body-format=storage")
        if (str(page["id"]) != page_id or page["title"] != title or page["status"] != "current"
                or str(page["parentId"]) != folder or str(page["spaceId"]) != space):
            raise ValueError("Pagina non attiva o spostata")
        version = page["version"]["number"]
        body = page["body"]["storage"]["value"]
        if type(version) is not int or version < 1 or not isinstance(body, str) or not body.strip():
            raise ValueError("Versione o contenuto non valido")
        method = "PUT"
        payload.update(id=page_id, version={"number": version + 1, "message": "Generate Checklist"})
    elif frozen:
        return f"{title}: nessuna pagina da aggiornare"
    else:
        method, path = "POST", "/pages"
        payload.update(parentId=folder, spaceId=space)

    content, changes = reconcile(body, gates, titles, frozen=frozen)
    if not changes:
        return f"{title}: invariata"
    for change in changes:
        print(change)
    if dry_run:
        return f"Dry run: {method} {title}, cartella {folder}"
    payload["body"] = {"representation": "storage", "value": content}
    result = client.call(method, path, payload)
    result_id = identifier(result.get("id"))
    if matches and result_id != page_id:
        raise ValueError("ID di risposta inatteso")
    return f"{title}: https://pagopa.atlassian.net/wiki/spaces/QA/pages/{result_id}"


def paths():
    scope = os.getenv("CHECKLIST_SCOPE", "single")
    product = os.getenv("CHECKLIST_PRODUCT", "")
    version = os.getenv("CHECKLIST_RELEASE", "")
    if scope == "all-active":
        return sorted(p for name in FOLDERS for p in (Path("releases") / name.lower()).glob("*.yaml"))
    if (scope != "single" or product not in ("send", "interop")
            or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*", version)):
        raise ValueError("Prodotto o versione non validi")
    return [Path("releases") / product / (version + ".yaml")]


def run():
    dry_run = os.getenv("CHECKLIST_DRY_RUN") != "false"
    failed = False
    for path in paths():
        try:
            if path.is_symlink():
                raise ValueError("Manifest non valido")
            release = yaml.load(path.read_text(encoding="utf-8"), Loader=ManifestLoader)["release"]
            if release["status"] not in STATES:
                raise ValueError("Stato release non valido")
            if release["status"] not in ("in-progress", "execution"):
                print(f"{path}: {release['status']}, esclusa")
                continue
            validate(release)
            if release["product"].lower() != path.parent.name or release["version"] != path.stem:
                raise ValueError("Prodotto o versione incoerenti con il percorso")
            print(publish(release, Client(), dry_run))
        except XMLSyntaxError as exc:
            print(f"{path}: XML generato non valido (codice {exc.code}), riga {exc.lineno}, "
                  f"colonna {exc.position[1]}, nessuna scrittura", file=sys.stderr)
            failed = True
        except (ValueError, KeyError, TypeError, OSError, HTTPException, yaml.YAMLError) as exc:
            print(f"{path}: {exc}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(run())
