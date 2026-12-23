"""Publish only completed validation results. Never parse workflow logs."""
import json
import os
from pathlib import Path
import re


def describe(message):
    duplicates = re.findall(r"· (.+?): divergent scenario versions", message)
    paths = re.findall(r"[^/\s:]+\.feature", message)
    filename = paths[0] + " · " if paths else ""
    if duplicates:
        return filename + "Versioni discordanti. Verifica gli ID " + ", ".join(duplicates)
    if "Manual scenario needs @work-item:" in message:
        return filename + "Manca il tag @work-item per " + message.split("QA-<number>: ")[-1]
    return " ".join(message.split())


def warn(message):
    data = message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    print(f"::warning::{data}", flush=True)


def publish(issues, validated, snapshot, trace):
    run = os.environ["GITHUB_RUN_ID"]
    report = {epic: {"run": run, "stage": stage, "message": describe(message)[:500]}
              for epic, (stage, message) in issues.items()}
    grouped = {}
    for epic, (stage, message) in issues.items():
        grouped.setdefault((stage, message), []).append(epic)
    lines = [f"Epic validate per Xray: {len(validated)} · Epic escluse: {len(issues)}"]
    for (stage, message), epics in grouped.items():
        label = "PST non aggiornato" if stage == "PST" else "Validazione Xray fallita"
        title = f"{', '.join(epics)} · {label}"
        warn(f"{title} · {describe(message)}")
        lines.extend(["", title, "", *("    " + line for line in message.splitlines())])
    if trace:
        lines.extend(["", f"Tracciabilità · scenari da verificare: {sum(map(len, trace.values()))} · Epic: {len(trace)}", ""])
    for epic, findings in trace.items():
        report.setdefault(epic, {"run": run})["trace"] = findings
        for item in findings:
            problem = "malformato" if item["reason"] == "malformed" else "mancante"
            detail = (f"{epic} · @work-item {problem} · {item['repository']}/{item['branch']} · "
                      f"{item['path']} · {item['scenario']}")
            warn(detail)
            lines.append("    " + " ".join(detail.split()))
    path = Path(os.environ["PST_OUTPUT_DIR"]) / "generation-issues.json"
    if path.exists():
        previous = json.loads(path.read_text(encoding="utf-8"))
        for epic, issue in report.items():
            prior = previous.get(epic, {})
            if prior and {**issue, "run": prior.get("run")} == prior:
                issue["run"] = prior["run"]
    path.write_text(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
        if (path.parent / "xray-blocks.json").exists():
            out.write("has_blocks=true\n")
        out.write(f"validated_snapshot={snapshot}\nvalidated_epics={','.join(sorted(validated))}\n")
    return lines
