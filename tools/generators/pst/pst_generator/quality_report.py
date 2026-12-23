"""Read completed generation results locally. Never decide which Epic to sync."""
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import re

from .cli import release_metadata_for_qa_epic, work_item_ids_for_qa_epic
from .collection import active_source_specs
from .run_cache import phase


def literal(value):
    # Scenario names, diagnostics and manifest fields are contributor-controlled.
    text = " ".join(value.split()).replace("`", "ʼ").replace("##[", "＃＃[")
    return f"`{text}`"


def conflict_details(epic, message):
    conflicts = {}
    for block in message.split("\n\n"):
        header, _, sources = block.partition("\n")
        match = re.fullmatch(re.escape(epic) + r" · (.+): divergent scenario versions", header)
        if not match:
            return []  # Preserve other diagnostics, including cross-repository conflicts.
        locations = tuple(dict.fromkeys(line.strip().removeprefix("- ") for line in sources.splitlines()))
        conflicts.setdefault(locations, []).append(match[1])
    lines = []
    for locations, ids in conflicts.items():
        lines.append("- ID con versioni discordanti — " + ", ".join(map(literal, ids)))
        for location in locations:
            lines.append("  - " + literal(location))
    return lines + ["- Allineare le versioni dello stesso scenario o assegnare ID distinti a scenari diversi."]


def trace_details(epic, findings):
    groups = defaultdict(list)
    for item in findings:
        groups[item["repository"], item["branch"], item["path"], item["manual"], item["reason"]].append(item["scenario"])
    lines = []
    for (repo, branch, path, manual, reason), names in sorted(groups.items()):
        kind = "manuali" if manual else "automatici"
        problem = "malformato" if reason == "malformed" else "mancante"
        lines.extend(["", f"**@work-item {problem}** · Scenari {kind} ({len(names)})",
                      "", " · ".join(map(literal, (repo, branch, path))), ""])
        lines.extend("- " + literal(name) for name in names)
    if groups:
        lines.extend(["", f"Verificare la Epic di appartenenza e correggere il tag. "
                      f"Usare `@work-item:{epic}` solo per gli scenari di questa Epic."])
    return lines


def render(repo, report, pst_errors, validated):
    excluded = {epic for epic, issue in report.items() if issue.get("stage")}
    # A branch may be shared by multiple Epic. Count its findings only once.
    findings = Counter()
    for issue in report.values():
        findings |= Counter((i["repository"], i["branch"], i["path"], i["scenario"], i["manual"], i["reason"])
                            for i in issue.get("trace", []))
    missing = sum(count for item, count in findings.items() if item[-1] == "missing")
    conflicts = sum(len(re.findall(r"^QA-\d+ · .+?: divergent scenario versions", msg, re.M))
                    for msg in pst_errors.values())
    lines = ["## Scenario Quality Report", "",
             f"Epic esaminate: {len(validated | excluded)} · Con segnalazioni: {len(report)} · "
             f"Validate per Xray: {len(validated)} · Escluse: {len(excluded)}", "",
             f"`@work-item` mancanti: {missing} · Malformati: {sum(findings.values()) - missing} · ID discordanti: {conflicts}"]
    if not report:
        return "\n".join(lines + ["", "Nessuna anomalia rilevata."]) + "\n"

    lines.extend(["", "Gli assegnatari sono quelli del manifest di release."])
    primary = active_source_specs(repo, primary_only=True)
    for epic in sorted(report, key=lambda key: (key not in excluded, key)):
        issue = report[epic]
        ids = work_item_ids_for_qa_epic(repo, epic)
        people = sorted({name for release in release_metadata_for_qa_epic(repo, epic)
                         for name in release["resources"]})
        critical = any(item["reason"] == "malformed" for item in issue.get("trace", []))
        level = "🔴 Errore" if epic in excluded or critical else "🟡 Avviso"
        lines.extend(["", f"### {level} · {literal(epic)} · "
                      f"{', '.join(map(literal, ids)) or 'Work item non indicato'} — "
                      f"{', '.join(map(literal, people)) or 'Da assegnare'}", ""])
        stage = issue.get("stage")
        if stage:
            impact = "PST non aggiornato" if stage == "PST" else "Validazione Xray fallita"
            lines.append(f"**{impact}**")
            for name, branch in primary.get(epic, []):
                lines.append(f"- Fonte da manifest · {literal(name or repo.name)} · {literal(branch)}")
            message = pst_errors.get(epic, issue["message"])
            lines.extend(conflict_details(epic, message) or ["- " + literal(message)])
        else:
            lines.append("Validazione Xray superata. Verificare la tracciabilità degli scenari.")
        lines.extend(trace_details(epic, issue.get("trace", [])))
    return "\n".join(lines) + "\n"


@phase("Report qualità scenari")
def main():
    report = Path(os.environ["PST_OUTPUT_DIR"]) / "generation-issues.json"
    validation = Path(os.environ["PST_VALIDATION_FILE"])
    markdown = render(Path(os.environ["GITHUB_WORKSPACE"]), json.loads(report.read_text(encoding="utf-8")),
                      json.loads(validation.read_text(encoding="utf-8"))["issues"],
                      set(filter(None, os.environ["VALIDATED_EPICS"].split(","))))
    print(markdown, end="")
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as stream:
        data = markdown.encode("utf-8")
        if len(data) > 1_000_000:
            markdown = data[:990_000].decode("utf-8", "ignore").rsplit("\n", 1)[0]
            markdown += "\n\nReport completo nello step Report Scenario Quality Issues.\n"
        stream.write(markdown)


if __name__ == "__main__":
    main()
