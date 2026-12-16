"""Reconcile managed checks in Confluence storage, keeping manual cells intact."""
from html import escape

from lxml import etree as ET

AC = "{http://atlassian.com/content}"
ROOT = '<root xmlns:ac="http://atlassian.com/content" xmlns:ri="http://atlassian.com/resource/identifier">'
GREY = "background-color: #e9ebee;"
HEADERS = ("Stato", "Work item e strategia (non modificare)", "Autore del check",
           "Suite aggiuntive", "Tipo di configurazione", "Link tracciabilità / Evidenze e note")
BADGE = ('<ac:structured-macro ac:name="status">'
         '<ac:parameter ac:name="title">REMOVED</ac:parameter>'
         '<ac:parameter ac:name="colour">Grey</ac:parameter></ac:structured-macro>')


def parse(body):
    parser = ET.XMLParser(resolve_entities=False, no_network=True, strip_cdata=False)
    return ET.fromstring(ROOT + body + "</root>", parser)


def fragment(value):
    return parse(value)[0]


def marker(key):
    return ('<ac:structured-macro ac:name="anchor">'
            f'<ac:parameter ac:name="">qac-{escape(key)}</ac:parameter></ac:structured-macro>')


def markers(node):
    return [p.text[4:] for m in node.iter(AC + "structured-macro")
            if m.get(AC + "name") == "anchor"
            for p in m.findall(AC + "parameter") if (p.text or "").startswith("qac-")]


def row_id(check):
    return check.key.lower().replace("::", "-").replace("_", "-")


def scope(check, titles):
    lines = "".join(f'<p><a href="https://pagopa.atlassian.net/browse/{key}">{key}</a> '
                    f'{escape(titles[key])}</p>' for key in check.items)
    return fragment(f'<td><p>{marker(row_id(check))}<strong>{escape(check.strategy)}</strong></p>{lines}</td>')


def heading(gate):
    date = gate.validation_start.strftime("%d/%m/%Y") if gate.validation_start else "da definire"
    return (f'<h2>{marker("gate-" + gate.environment)}Sessione di validazione '
            f'{escape(gate.environment.upper())} · Inizio {date}</h2>')


def table(headers):
    return "<table><tbody><tr>" + "".join(f"<th><p>{h}</p></th>" for h in headers) + "</tr></tbody></table>"


def visible(node):
    return " ".join(" ".join(node.itertext()).split())


def reconcile(body, gates, titles):
    changes = []
    creating = body is None
    if creating:
        body = ('<p>Per ogni verifica completata indicare autore e link Jira all’evidenza. '
                'Motivare nelle note le verifiche non ripetute. Le righe REMOVED sono fuori perimetro.</p>'
                f'<h2>{marker("notes")}Note per il rilascio e approvazioni aggiuntive</h2>'
                + table(("ID", "Dettaglio nota", "Feedback del Servizio")).replace(
                    "</tbody>", "<tr><td/><td/><td/></tr></tbody>"))
    root = parse(body)
    notes = [h for h in root.findall("h2") if markers(h) == ["notes"]]
    if len(notes) != 1:
        raise ValueError("Pagina non riconosciuta o ancora note mancante. Nessuna sovrascrittura.")
    sections = {}
    for h in root.findall("h2"):
        ids = markers(h)
        if not ids or not ids[0].startswith("gate-"):
            continue
        env = ids[0][5:]
        tab = h.getnext()
        if (len(ids) != 1 or env in sections or tab is None or tab.tag != "table"
                or len(tab.findall("tbody")) != 1):
            raise ValueError("Sezione Quality Gate non riconosciuta")
        sections[env] = h
    if not creating and not sections:
        raise ValueError("Quality Gate non riconosciuti")
    desired = {g.environment: g for g in gates}
    for env, gate in desired.items():
        if env not in sections:
            h = fragment(heading(gate))
            notes[0].addprevious(h)
            notes[0].addprevious(fragment(table(HEADERS)))
            sections[env] = h
            changes.append(f"Nuova sessione {env}")
    seen = {"notes"}
    for env, h in sections.items():
        seen.add("gate-" + env)
        gate = desired.get(env)
        if gate and visible(h) != visible(fragment(heading(gate))):
            updated = fragment(heading(gate))
            root.replace(h, updated)
            h = updated
            changes.append(f"Inizio sessione aggiornato per {env}")
        tbody = h.getnext().find("tbody")
        rows = tbody.findall("tr")
        if not rows or [visible(c) for c in rows[0]] != list(HEADERS):
            raise ValueError(f"{env}: colonne modificate, aggiornamento interrotto")
        pending = {row_id(c): c for c in gate.checks} if gate else {}
        for row in rows[1:]:
            if len(row) != 6 or any(c.tag != "td" or c.get("rowspan", "1") != "1"
                                    or c.get("colspan", "1") != "1" for c in row):
                raise ValueError(f"{env}: struttura riga non valida")
            cell = row[1]
            ids = markers(cell)
            if len(ids) != 1 or ids[0] in seen or not ids[0].startswith(env + "-"):
                raise ValueError(f"{env}: identificativo di riga mancante o duplicato")
            key = ids[0]
            seen.add(key)
            check = pending.pop(key, None)
            removed = any(p.get(AC + "name") == "title" and p.text == "REMOVED"
                          for p in cell.iter(AC + "parameter"))
            if not check:
                if not removed:
                    cell.insert(0, fragment(f"<p>{BADGE}</p>"))
                    row.set("style", (row.get("style", "").rstrip(";") + ";" + GREY).lstrip(";"))
                    changes.append(f"REMOVED {key}")
                continue
            new = scope(check, titles)
            if removed or visible(cell) != visible(new) or cell.xpath(".//a/@href") != new.xpath(".//a/@href"):
                if removed:
                    style = row.get("style", "").replace(GREY, "").strip("; ")
                    if style:
                        row.set("style", style + ";")
                    else:
                        row.attrib.pop("style", None)
                if removed or cell.xpath(".//a/@href") != new.xpath(".//a/@href"):
                    changes.append(f"ATTENZIONE {key}: rivalutare le evidenze conservate")
                row.replace(cell, new)
                changes.append(f"Aggiornata {key}")
        for key, check in pending.items():
            row = ET.SubElement(tbody, "tr")
            row.append(fragment("<td><p>⏳</p></td>"))
            row.append(scope(check, titles))
            for _ in range(4):
                row.append(fragment("<td><p /></td>"))
            seen.add(key)
            changes.append(f"Aggiunta {key}")
    found = markers(root)
    if set(found) != seen or len(found) != len(seen):
        raise ValueError("Ancore spostate o duplicate. Nessuna scrittura.")
    if not changes:
        return body, []
    xml = ET.tostring(root, encoding="unicode")
    return xml[xml.index(">") + 1:-len("</root>")], changes
