import re
from collections import Counter
from datetime import date
from html import escape
from urllib.parse import quote

from .core import Step, TestCase


DISCLAIMER = ("Le verifiche descritte in questo e in tutti i documenti di progettazione "
              "coprono esclusivamente le funzionalità applicative lato software. "
              "Operazioni che coinvolgono hardware dei dispositivi (es. camera, lettura "
              "QR code, NFC, sensori, risoluzioni) vengono eseguite se possibile, in "
              "funzione del device disponibile al momento, ma non sono testate su "
              "dispositivi diversi.")


def issue_label(key: str, base_url: str, statuses: dict[str, str], html_output: bool = False) -> str:
    label = escape(key) if html_output else key
    if base_url:
        url = f'{base_url}/browse/{quote(key, safe="")}'
        label = f'<a href="{escape(url, quote=True)}">{label}</a>' if html_output else f'[{label}]({url})'
    status = statuses.get(key, 'Non disponibile').replace('\n', ' ').replace('\r', ' ')
    return f'{label} — {escape(status)}' if html_output else f'{label} — {escape(status).replace("|", "&#124;")}'


def replace_quoted_values(text: str, value_terms: dict[str, str]) -> str:
    """Apply exact value mappings inside straight or typographic double quotes."""
    if not value_terms:
        return text
    text = re.sub(r'"([^"]+)"',
                  lambda match: f'"{value_terms.get(match.group(1), match.group(1))}"', text)
    return re.sub(r'“([^”]+)”',
                  lambda match: f'“{value_terms.get(match.group(1), match.group(1))}”', text)


def _scenario_sections(tests: list[TestCase]):
    # Keep standalone scenarios outside the last Rule, even when IDs interleave.
    standalone = []
    sections = {}
    for test in tests:
        rule = test.semantic_content.get("rule")
        if rule is None:
            standalone.append(test)
            continue
        source = test.sources[0] if test.sources else {}
        key = (source.get("repo"), source.get("path"), rule["name"], test.rule_occurrence)
        sections.setdefault(key, []).append(test)
    for test in standalone:
        yield [], "###", test
    for number, cases in enumerate(sections.values(), 1):
        title = cases[0].semantic_content["rule"]["name"]
        heading = [f"### Regola di business {number:02d}", ""]
        if title:
            heading.extend([f"> **{escape(title)}**", ""])
        for test in cases:
            yield heading, "####", test
            heading = []


def render_document(
    tests: list[TestCase],
    business_terms: dict[str, str] | None = None,
    value_terms: dict[str, str] | None = None,
    status_terms: dict[str, str] | None = None,
    include_technical_codes: bool = False,
    layout: str = "cards",
    technical_details: str = "none",
    qa_epic: str | None = None,
    work_item_ids: list[str] | None = None,
    updated_on: date | None = None,
    excluded_fields: list[str] | None = None,
    field_value_phrases: dict[str, dict[str, str]] | None = None,
    step_phrases: list[dict[str, str]] | None = None,
    jira_base_url: str = "",
    jira_statuses: dict[str, str] | None = None,
    versions: list[dict] | None = None,
    releases: list[dict] | None = None,
    reviewers: list[str] | None = None,
) -> str:
    business_terms = business_terms or {}
    value_terms = value_terms or {}
    status_terms = status_terms or {}
    excluded_fields = excluded_fields or []
    field_value_phrases = field_value_phrases or {}
    step_phrases = step_phrases or []
    show_jira_status = jira_statuses is not None
    jira_statuses = jira_statuses or {}
    if not isinstance(excluded_fields, list) or any(not isinstance(field, str) for field in excluded_fields):
        raise ValueError("output.exclude_fields must be a list of field names")
    if layout != "cards":
        raise ValueError(f"Unsupported layout: {layout}")
    if technical_details not in {"none", "compact", "full"}:
        raise ValueError(f"Unsupported technical_details mode: {technical_details}")
    title = f"PST — {qa_epic}" if qa_epic else "PST — Casi di test"
    def people(names, fallback="Da definire"):
        unique = sorted({name.strip() for name in names if name.strip()}, key=str.casefold)
        return ", ".join(escape(" ".join(name.split())).replace("|", "&#124;")
                         .replace("[", "&#91;").replace("]", "&#93;") for name in unique) or fallback

    owners = people(name for release in releases or [] for name in release.get("resources", []))
    contributors = people(name for test in tests for name in test.contributors)
    approvals = people(reviewers or [], "In attesa di approvazione" if reviewers is not None else "Non disponibile")
    lines = [f"# {title}", "", "## Informazioni generali", "",
             "| Campo | Valore | Note |", "| --- | --- | --- |",
             f"| Work-item | {', '.join(issue_label(key, jira_base_url, jira_statuses) for key in work_item_ids) if work_item_ids and show_jira_status else ', '.join(work_item_ids or []) or 'Da definire'} | Work-item associati |",
             f"| QA Epic | {issue_label(qa_epic, jira_base_url, jira_statuses) if qa_epic and show_jira_status else qa_epic or 'Da definire'} | Epic associata |",
             f"| Responsabile | {owners} | Manifest di release |",
             f"| Contributor | {contributors} | Autori degli scenari |",
             f"| Reviewer | {approvals} | Approvazione PR |",
             f"| Data aggiornamento | {(updated_on or date.today()).strftime('%d/%m/%Y')} | Generata automaticamente |",
             f"| Scenari | {len(tests)} | |", ""]
    for release in releases or []:
        def cell(value):
            return escape(str(value)).replace('|', '&#124;').replace('\n', ' ').replace('\r', ' ')
        label = f"{release['product']} {release['version']}"
        notes = f"Stato: {release['status']}"
        if release.get('fix_version'):
            notes += f"; Fix Version: {release['fix_version']}"
        lines.insert(-1, f"| Release | {cell(label)} | {cell(notes)} |")
    if versions:
        lines.extend(["<details>", "<summary>Storico versioni</summary>", "",
                      "| Versione | Data | Modifica |", "| --- | --- | --- |"])
        lines.extend(f"| {row['version']} | {row['date']} | {row['description']} |"
                     for row in reversed(versions))
        lines.extend(["", "</details>", ""])
    lines.extend(["**DISCLAIMER**", "", DISCLAIMER, "", "## Casi di test", ""])
    for heading, level, test in _scenario_sections(tests):
        lines.extend(heading)
        groups = _group_steps(test.steps)
        short_id = _compact_id(test.test_id)
        lines.extend([f"{level} {short_id}", "", f"> {replace_quoted_values(test.title, value_terms)}"])
        if test.description:
            lines.append(">")
            lines.extend(f"> {_escape_markdown(replace_quoted_values(line, value_terms))}" if line else ">"
                         for line in test.description.splitlines())
        lines.append("")
        if test.last_change_authors:
            authors = ", ".join(_escape_markdown(author) for author in test.last_change_authors)
            lines.extend([f"**Autori dell’ultima modifica:** {authors}", ""])
        columns = []
        if groups["Given"]:
            given = _step_cell(groups["Given"], status_terms, include_technical_codes,
                               value_terms, business_terms, show_tables=True,
                               excluded_fields=excluded_fields,
                               field_value_phrases=field_value_phrases,
                               step_phrases=step_phrases)
            columns.append(("Precondizioni<br><small>(Given)</small>", given))
        if groups["When"]:
            columns.append(("Azione<br><small>(When)</small>",
                            _step_cell(groups["When"], status_terms, include_technical_codes,
                                       value_terms, business_terms, show_tables=technical_details == "full",
                                       excluded_fields=excluded_fields,
                                       field_value_phrases=field_value_phrases,
                                       step_phrases=step_phrases)))
        if test.examples and test.examples.rows:
            columns.append(("Combinazioni<br><small>(Examples)</small>",
                            _examples_cell(test.examples, business_terms, value_terms)))
        if groups["Then"]:
            expected_text = " ".join(step.text for step in groups["Then"])
            outcome = ("🟢 **Positivo**<br>" if re.search(r"\b(200|201)\b", expected_text) else
                       "🔴 **Negativo**<br>" if re.search(r"\b(403|409|400)\b", expected_text) else "")
            columns.append(("Esito atteso<br><small>(Then)</small>", outcome +
                            _step_cell(groups["Then"], status_terms, include_technical_codes,
                                       value_terms, business_terms,
                                       show_tables=technical_details == "full", mark_duplicates=True,
                                       excluded_fields=excluded_fields,
                                       field_value_phrases=field_value_phrases,
                                       step_phrases=step_phrases)))
        lines.extend(["| " + " | ".join(label for label, _ in columns) + " |",
                      "| " + " | ".join("---" for _ in columns) + " |",
                      "| " + " | ".join(value for _, value in columns) + " |", ""])
        lines.extend(
            [
                "<details>",
                "<summary>Tracciabilità</summary>",
                "",
                f"- Test ID: `{test.test_id}`",
                f"- Tag: {', '.join(f'`{tag}`' for tag in test.tags) if test.tags else 'nessuno'}",
                "",
                "</details>",
                "",
                "---",
                "",
            ]
        )
    return "\n".join(lines).rstrip() + "\n"


def _table_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", "<br>")


def _step_cell(steps: list[Step], status_terms: dict[str, str],
               include_technical_codes: bool, value_terms: dict[str, str],
               business_terms: dict[str, str], show_tables: bool = False,
               mark_duplicates: bool = False,
               excluded_fields: list[str] | None = None,
               field_value_phrases: dict[str, dict[str, str]] | None = None,
               step_phrases: list[dict[str, str]] | None = None) -> str:
    rendered = []
    counts = Counter(step.text for step in steps) if mark_duplicates else {}
    seen = {}
    for step in steps:
        item = "• " + _table_cell(_format_step(step.text, status_terms,
                                               include_technical_codes, value_terms,
                                               step_phrases, business_terms))
        if mark_duplicates and counts[step.text] > 1:
            seen[step.text] = seen.get(step.text, 0) + 1
            item += f" <small>(verifica {seen[step.text]}/{counts[step.text]})</small>"
        if show_tables and step.table:
            data = _format_tables([step], business_terms, value_terms, excluded_fields,
                                  field_value_phrases)
            if data != "—":
                item += "<br>&nbsp;&nbsp;" + data.replace("<br>", "<br>&nbsp;&nbsp;")
        rendered.append(item)
    return "<br>".join(rendered)


def _examples_cell(table, business_terms: dict[str, str], value_terms: dict[str, str]) -> str:
    headers = [business_terms.get(header, header) for header in table.headers or []]
    return "<br>".join("; ".join(f"**{_table_cell(header)}:** {_table_cell(value_terms.get(value, value))}"
                                  for header, value in zip(headers, row)) for row in table.rows)


def _render_examples(table, business_terms: dict[str, str], value_terms: dict[str, str]) -> str:
    headers = [business_terms.get(header, header) for header in table.headers or []]
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    lines.extend("| " + " | ".join(value_terms.get(value, value) for value in row) + " |"
                 for row in table.rows)
    return "\n".join(lines)


def _compact_id(test_id: str) -> str:
    if "-TC" in test_id:
        return "TC" + test_id.split("-TC", 1)[1]
    return test_id


def _group_steps(steps: list[Step]) -> dict[str, list[Step]]:
    groups: dict[str, list[Step]] = {"Given": [], "When": [], "Then": []}
    current = "Given"
    for step in steps:
        keyword = step.keyword.split()[0]
        if keyword in groups:
            current = keyword
        groups[current].append(step)
    return groups


def _format_step_list(
    steps: list[Step],
    status_terms: dict[str, str] | None = None,
    include_technical_codes: bool = False,
    value_terms: dict[str, str] | None = None,
) -> list[str]:
    if not steps:
        return ["_Nessun elemento rilevato._"]
    return [
        f"- {_format_step(step.text, status_terms or {}, include_technical_codes, value_terms or {}).replace('|', '\\|')}"
        for step in steps
    ]


def _format_step(text: str, status_terms: dict[str, str], include_technical_codes: bool,
                 value_terms: dict[str, str] | None = None,
                 step_phrases: list[dict[str, str]] | None = None,
                 business_terms: dict[str, str] | None = None) -> str:
    text = _apply_step_phrases(text, step_phrases or [], business_terms or {})
    text = replace_quoted_values(text, value_terms or {})
    match = re.search(r"(?:codice di stato|status code|HTTP)\s+(\d{3})", text, re.IGNORECASE)
    if not match:
        return _highlight_quoted_values(text)
    code = match.group(1)
    description = status_terms.get(code)
    if not description:
        return _highlight_quoted_values(text)
    return f"{_escape_markdown(description)} — HTTP {code}" if include_technical_codes else _escape_markdown(description)


def _apply_step_phrases(text: str, rules: list[dict[str, str]],
                        business_terms: dict[str, str]) -> str:
    for rule in rules:
        source, target = rule["source"], rule["target"]
        names = re.findall(r"\{([A-Za-z_][A-Za-z0-9_]*)\}", source)
        pattern = re.escape(source)
        for name in names:
            pattern = pattern.replace(r"\{" + name + r"\}", f'(?P<{name}>[^\"]+)')
        match = re.match(pattern, text)
        if not match:
            continue
        suffix = text[match.end():]
        if suffix and not suffix.startswith(" con "):
            continue
        for name, value in match.groupdict().items():
            target = target.replace("{" + name + "}", value)
        suffix = re.sub(r"^ con ([A-Za-z_][A-Za-z0-9_]*)(?=\s|$)",
                        lambda found: " con " + business_terms.get(found.group(1), found.group(1)),
                        suffix)
        return target + suffix
    return text


def _escape_markdown(text: str) -> str:
    return text.replace("<", "&lt;").replace(">", "&gt;")


def _highlight_quoted_values(text: str) -> str:
    escaped = _escape_markdown(text)
    return re.sub(r'"([^"]+)"|“([^”]+)”',
                  lambda match: f'<small><code>{(match.group(1) or match.group(2)).replace("`", "&#96;")}</code></small>',
                  escaped)


def _format_tables(steps: list[Step], business_terms: dict[str, str], value_terms: dict[str, str],
                   excluded_fields: list[str] | None = None,
                   field_value_phrases: dict[str, dict[str, str]] | None = None) -> str:
    values = []
    excluded = set(excluded_fields or [])
    for step in steps:
        if not step.table:
            continue
        for field, value in step.table.key_values:
            if field not in excluded:
                values.append(_format_value(field, value, business_terms, value_terms,
                                            field_value_phrases or {}))
    return "<br>".join(value.replace("|", "\\|") for value in values) or "—"


def _format_value(field: str, value: str, business_terms: dict[str, str], value_terms: dict[str, str],
                  field_value_phrases: dict[str, dict[str, str]]) -> str:
    label = _escape_markdown(business_terms.get(field, _humanize_field(field)))
    phrase = field_value_phrases.get(field, {}).get(value)
    if phrase is None:
        phrase = field_value_phrases.get("*", {}).get(value)
    if phrase is not None:
        return f"<small>{_escape_markdown(phrase).replace('{field}', label)}</small>"
    if "," in value:
        return _format_list(label, value, value_terms)
    label = f"<small><strong>{label}:</strong>"
    normalized = value_terms.get(value, value)
    if normalized == value:
        for source, target in value_terms.items():
            normalized = normalized.replace(source, target)
    if normalized in {"vuoto", "composto solo da spazi"}:
        return f"{label} {normalized}</small>"
    if normalized == "non valorizzato":
        return f"{label} non valorizzato</small>"
    return f"{label} <code>{_escape_markdown(normalized).replace('`', '&#96;')}</code></small>"


def _format_list(label: str, value: str, value_terms: dict[str, str]) -> str:
    descriptions = []
    for item in value.split(","):
        item = item.strip()
        normalized = value_terms.get(item, item)
        if normalized == "vuoto":
            descriptions.append("un elemento vuoto")
        elif normalized == "non valorizzato":
            descriptions.append("un elemento non valorizzato")
        elif normalized == "composto solo da spazi":
            descriptions.append("un elemento composto solo da spazi")
        elif re.match(r"https?://", item, re.IGNORECASE):
            descriptions.append("un URL valido")
        else:
            descriptions.append(f'un elemento valorizzato con "{normalized}"')
    prefix = f"La lista degli {label}" if label.lower().startswith("url ") else f"La lista di {label}"
    return f"{prefix} contiene " + _join_descriptions(descriptions)


def _join_descriptions(descriptions: list[str]) -> str:
    if len(descriptions) == 1:
        return descriptions[0]
    if len(descriptions) == 2:
        return f"{descriptions[0]} e {descriptions[1]}"
    return ", ".join(descriptions[:-1]) + " e " + descriptions[-1]


def _humanize_field(field: str) -> str:
    words = re.sub(r"(?<!^)(?=[A-Z])", " ", field).replace("_", " ").lower()
    return words
