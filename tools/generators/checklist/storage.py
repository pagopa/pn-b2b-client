"""Reconcile managed checks in Confluence storage, keeping manual cells intact."""
from collections import defaultdict
from copy import deepcopy
from datetime import datetime
from html import escape
from html.entities import name2codepoint
import re
from zoneinfo import ZoneInfo

from lxml import etree as ET

from .checklist_generator import Check, STANDARD

AC = "{http://atlassian.com/content}"
ROOT = '<root xmlns:ac="http://atlassian.com/content" xmlns:ri="http://atlassian.com/resource/identifier">'
GREY = "background-color: #e9ebee;"
HEADERS = ("Stato", "Work item e strategia (non modificare)", "Autore del check",
           "Suite aggiuntive", "Tipo di configurazione", "Link tracciabilità / Evidenze e note")
WIDTHS = (76, 380, 135, 145, 174, 290)
LEGACY_INTRO = ("Per ogni verifica completata indicare autore e link Jira all’evidenza. "
                "Motivare nelle note le verifiche non ripetute. Le righe REMOVED sono fuori perimetro.")
INSTRUCTIONS = (
    '<p><strong>La compilazione completa della lista è propedeutica alla comunicazione del '
    '<code>Ready To Prod</code> da parte di uno dei lead di QA.</strong></p>'
    '<ac:structured-macro ac:name="info"><ac:rich-text-body>'
    '<p>Per ogni verifica completata è obbligatorio indicare l’autore e aggiungere il link '
    'alla issue Jira che documenta il lavoro svolto.</p>'
    '<p>Si prega di compilare la lista in modo chiaro e preciso.</p>'
    '</ac:rich-text-body></ac:structured-macro>'
    '<ac:structured-macro ac:name="tip"><ac:rich-text-body>'
    '<p>Sostituire ⏳ con ✅ appena l’attività viene completata.</p>'
    '<p>Usare ⛔ se la release in corso non richiede il test. Motivare nelle note le verifiche '
    'non ripetute. Le righe REMOVED sono fuori perimetro.</p>'
    '</ac:rich-text-body></ac:structured-macro>'
)
BADGE = ('<ac:structured-macro ac:name="status">'
         '<ac:parameter ac:name="title">REMOVED</ac:parameter>'
         '<ac:parameter ac:name="colour">Grey</ac:parameter></ac:structured-macro>')


# Confluence can return XHTML entities without a DTD. Preserve literal XML sections.
_XHTML = re.compile(r"<!\[CDATA\[.*?\]\]>|<!--.*?-->|<\?.*?\?>|&([A-Za-z][A-Za-z0-9]*);", re.S)


def _xml_reference(match):
    name = match.group(1)
    if name in name2codepoint and name not in ("amp", "lt", "gt", "quot", "apos"):
        return f"&#{name2codepoint[name]};"
    return match.group(0)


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


STRATEGY_STYLE = ("background-color: #E9F2FF; color: #0C66E4; "
                  "border-radius: 4px; padding: 1px 4px;")


def upgrade_removed_scope(cell):
    """Reuse historical content since the manifest no longer supplies these items."""
    changed = False
    for paragraph in cell.findall("p"):
        strategy = paragraph.find("strong")
        if strategy is not None and markers(paragraph):
            strategy.tag = "span"
            strategy.set("style", STRATEGY_STYLE)
        elif paragraph.find(".//a") is None:
            continue
        paragraph.tag = "h6"
        changed = True
    return changed


def scope(check, titles):
    lines = "".join(f'<h6><a href="https://pagopa.atlassian.net/browse/{key}">{key}</a> '
                    f'{escape(titles[key])}</h6>' for key in check.items)
    return fragment(f'<td><h6>{marker(row_id(check))}'
                    f'<span style="{STRATEGY_STYLE}">'
                    f'{escape(check.strategy)}</span></h6>{lines}</td>')


def heading(gate):
    date = gate.validation_start.strftime("%d/%m/%Y") if gate.validation_start else "da definire"
    return (f'<h2>{marker("gate-" + gate.environment)}Sessione di validazione '
            f'{escape(gate.environment.upper())} · Inizio {date}</h2>')


def table(headers):
    return "<table><tbody><tr>" + "".join(f"<th><p>{h}</p></th>" for h in headers) + "</tr></tbody></table>"


def visible(node):
    return " ".join(" ".join(node.itertext()).split())


def has_status(cell, title):
    return any(p.get(AC + "name") == "title" and p.text == title
               for p in cell.iter(AC + "parameter"))


def strategy_notice(previous):
    return fragment(
        '<p><ac:structured-macro ac:name="status">'
        '<ac:parameter ac:name="title">STRATEGY CHANGED</ac:parameter>'
        '<ac:parameter ac:name="colour">Yellow</ac:parameter></ac:structured-macro>'
        f' Strategia precedente: {escape(previous)}. Rivalutare le evidenze.</p>')


def replacements(env, cells, pending):
    """Reserve exact matches (including historical rows) before pairing residuals."""
    old, new = defaultdict(list), defaultdict(list)
    for key, cell in cells.items():
        if key in pending or has_status(cell, "REMOVED"):
            continue
        links = cell.xpath(".//a/@href")
        if len(links) != 1:
            continue
        item = links[0].rsplit("/", 1)[-1]
        labels = cell.xpath("./h6/span | ./p/strong")
        if not labels:
            continue
        strategy = visible(labels[0])
        if strategy not in STANDARD and row_id(Check(env, strategy, (item,))) == key:
            old[item].append((key, strategy))
    for key, check in pending.items():
        if key not in cells and check.strategy not in STANDARD:
            new[check.items[0]].append(key)
    return {rows[0][0]: (new[item][0], rows[0][1])
            for item, rows in old.items() if len(rows) == len(new[item]) == 1}


def reconcile(body, gates, titles, *, frozen=False):
    if frozen and (not body or "STRATEGY CHANGED" not in body):
        return body, []
    changes = []
    creating = body is None
    if creating:
        body = (f'<h2>{marker("notes")}Note per il rilascio e approvazioni aggiuntive</h2>'
                + table(("ID", "Dettaglio nota", "Feedback del Servizio")).replace(
                    "</tbody>", "<tr><td/><td/><td/></tr></tbody>"))
    try:
        root = parse(_XHTML.sub(_xml_reference, body))
    except ET.XMLSyntaxError as exc:
        line, column = exc.position
        if line == 1:
            column = max(1, column - len(ROOT))
        error = exc.error_log.last_error.type_name if exc.error_log.last_error is not None else exc.code
        raise ValueError(f"Storage Confluence non valido ({error}), riga {line}, "
                         f"colonna {column}, nessuna scrittura") from exc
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
    stamps = [p for p in root.findall("p") if markers(p) == ["updated"]]
    if len(stamps) > 1:
        raise ValueError("Ultimo aggiornamento duplicato")
    migrate = not stamps
    if frozen and migrate:
        raise ValueError("Ultimo aggiornamento mancante")
    if migrate:
        if not creating:
            if root[0].tag != "p" or len(root[0]) or visible(root[0]) != LEGACY_INTRO:
                raise ValueError("Introduzione checklist non riconosciuta")
            root.remove(root[0])
        root[:0] = list(parse(f"<p>{marker('updated')}</p>" + INSTRUCTIONS))
        stamps = [root[0]]
        changes.append("Aggiornato layout checklist")
    desired = {} if frozen else {g.environment: g for g in gates}
    existing = set(sections)
    for env, gate in desired.items():
        if env not in sections:
            h = fragment(heading(gate))
            notes[0].addprevious(h)
            notes[0].addprevious(fragment(table(HEADERS)))
            sections[env] = h
            changes.append(f"Nuova sessione {env}")
    seen = {"notes", "updated"}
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
        label = f"QA session su {env.upper()}"
        if migrate or env not in existing:
            columns = ET.Element("colgroup")
            for width in WIDTHS:
                ET.SubElement(columns, "col", style=f"width: {width}px;")
            tab = h.getnext()
            for group in tab.findall("colgroup"):
                tab.remove(group)
            tab.insert(0, columns)
            rows[0].addnext(fragment(
                f'<tr><th colspan="6" style="{GREY}"><p style="text-align: center;">'
                f'<strong>{escape(label)}</strong></p></th></tr>'))
            rows = tbody.findall("tr")
        if (len(rows) < 2 or len(rows[1]) != 1 or rows[1][0].tag not in ("th", "td")
                or rows[1][0].get("colspan") != "6" or visible(rows[1]) != label):
            raise ValueError(f"{env}: riga ambiente non riconosciuta")
        cells = {}
        for row in rows[2:]:
            if len(row) != 6 or any(c.tag != "td" or c.get("rowspan", "1") != "1"
                                    or c.get("colspan", "1") != "1" for c in row):
                raise ValueError(f"{env}: struttura riga non valida")
            cell = row[1]
            ids = markers(cell)
            if len(ids) != 1 or ids[0] in seen or not ids[0].startswith(env + "-"):
                raise ValueError(f"{env}: identificativo di riga mancante o duplicato")
            key = ids[0]
            seen.add(key)
            cells[key] = cell
        swaps = {} if frozen else replacements(env, cells, pending)
        for key, cell in cells.items():
            row = cell.getparent()
            notices = [p for p in cell.findall("p") if has_status(p, "STRATEGY CHANGED")]
            if frozen:
                for notice in notices:
                    cell.remove(notice)
                    changes.append(f"Avviso cambio strategia rimosso {key}")
                continue
            previous = None
            if key in swaps:
                seen.remove(key)
                key, previous = swaps[key]
                seen.add(key)
            check = pending.pop(key, None)
            removed = has_status(cell, "REMOVED")
            if not check:
                if upgrade_removed_scope(cell):
                    changes.append(f"Aggiornato formato fuori perimetro {key}")
                if not removed:
                    cell.insert(0, fragment(f"<p>{BADGE}</p>"))
                    row.set("style", (row.get("style", "").rstrip(";") + ";" + GREY).lstrip(";"))
                    changes.append(f"REMOVED {key}")
                continue
            new = scope(check, titles)
            if previous:
                new.append(strategy_notice(previous))
                changes.append(f"ATTENZIONE {env} {check.items[0]}: {previous} → {check.strategy}. "
                               "Dati manuali conservati, rivalutare le evidenze.")
            else:
                for notice in notices:
                    new.append(deepcopy(notice))
            links_changed = cell.xpath(".//a/@href") != new.xpath(".//a/@href")
            if migrate or removed or links_changed or cell.find("p//a") is not None or visible(cell) != visible(new):
                if removed:
                    style = row.get("style", "").replace(GREY, "").strip("; ")
                    if style:
                        row.set("style", style + ";")
                    else:
                        row.attrib.pop("style", None)
                if removed or links_changed:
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
    now = datetime.now(ZoneInfo("Europe/Rome")).strftime("%d/%m/%Y %H:%M:%S %Z")
    root.replace(stamps[0], fragment(
        f'<p>{marker("updated")}<strong>Ultimo aggiornamento</strong> · {now}</p>'))
    xml = ET.tostring(root, encoding="unicode")
    return xml[xml.index(">") + 1:-len("</root>")], changes
