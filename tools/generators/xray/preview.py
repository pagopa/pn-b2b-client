"""Print a local, side-effect-free preview of Xray work items from one feature."""

import argparse
import json
import re
from pathlib import Path

from gherkin.parser import Parser
from gherkin.token_scanner import TokenScanner


def _format_clauses(clauses: list[str]) -> list[str]:
    return [f"• {clause}" for clause in clauses] if len(clauses) > 1 else clauses


def manual_steps(scenario: dict) -> list[dict]:
    """Group Gherkin setup, operation and assertions into Xray-style steps."""
    result = []
    setup = []
    phase = None
    current = None
    for step in scenario["steps"]:
        keyword = step["keyword"].strip()
        if keyword in {"Given", "When", "Then"}:
            phase = keyword
        elif keyword not in {"And", "But"} or phase is None:
            raise ValueError(f"Cannot convert step keyword {keyword!r} in {scenario['name']}")
        text = step["text"]
        details = []
        if "dataTable" in step:
            details.extend(" | ".join(cell["value"] for cell in row["cells"])
                           for row in step["dataTable"]["rows"])
        if "docString" in step:
            details.append(step["docString"]["content"])
        if phase == "Given":
            if result:
                raise ValueError(f"Given after an action cannot be converted in {scenario['name']}")
            setup.append("\n".join([text, *details]))
        elif phase == "When":
            if keyword == "When":
                current = {"action": [text], "data": _format_clauses(setup), "expected_result": ""}
                result.append(current)
                setup = []
            else:
                current["action"].append(text)
            current["data"].extend(details)
        elif phase == "Then":
            if current is None:
                # A verification without a pending When never repeats the action.
                current = {"action": ["-"], "data": _format_clauses(setup) or ["-"]}
                result.append(current)
                setup = []
            current["expected_result"] = "\n".join([text, *details])
            current = None
    for item in result:
        item["action"] = "\n".join(_format_clauses(item["action"]))
    if not result and setup:
        raise ValueError(f"Manual scenario contains only preconditions: {scenario['name']}")
    if not result:
        raise ValueError(f"Manual scenario has no convertible steps: {scenario['name']}")
    return result


def parse_document(source):
    return Parser().parse(TokenScanner(source))


def preview(source: str, *, target_epic=None, inherited=None, unassigned=None, document=None) -> dict | None:
    if document is None:
        document = parse_document(source)
    feature = document.get("feature")
    if not feature:
        raise ValueError("Input does not contain a Feature")

    groups = {}
    feature_tags = {tag["name"] for tag in feature.get("tags", [])}
    source_lines = source.splitlines()
    has_background = any("background" in child for child in feature["children"])
    for index, child in enumerate(feature["children"]):
        if "rule" in child:
            rule = child["rule"]
            rule_tags = feature_tags | {tag["name"] for tag in rule.get("tags", [])}
            for nested in rule.get("children", []):
                if "scenario" not in nested:
                    continue
                names = rule_tags | {tag["name"] for tag in nested["scenario"].get("tags", [])}
                if "@manual" not in names:
                    continue
                owners = {tag.removeprefix("@work-item:") for tag in names if re.fullmatch(r"@work-item:QA-[0-9]+", tag)}
                if target_epic and owners and target_epic not in owners:
                    continue
                if not owners and unassigned is not None:
                    unassigned.append(nested["scenario"]["name"])
                    continue
                raise ValueError(f"Manual scenarios inside Rule are not supported yet: {rule['name']}")
            continue
        scenario = child.get("scenario")
        if not scenario:
            continue
        tags = {tag["name"] for tag in scenario.get("tags", [])}
        if "@manual" not in tags:
            continue
        if inherited and inherited(feature, scenario):
            continue
        work_items = {tag.removeprefix("@work-item:") for tag in feature_tags | tags
                      if tag.startswith("@work-item:")}
        # A secondary branch can contribute to several Epics. A missing tag
        # belongs in its owner's diagnostics, never infer a deletion elsewhere.
        if (unassigned is not None and target_epic not in work_items
                and (not work_items or any(not re.fullmatch(r"QA-[0-9]+", key) for key in work_items))):
            unassigned.append(scenario["name"])
            continue
        for epic in work_items:
            if not re.fullmatch(r"QA-[0-9]+", epic):
                raise ValueError(f"Invalid QA Epic {epic!r}; expected QA-<number>")
        if not work_items:
            raise ValueError(f"Manual scenario needs @work-item:QA-<number>: {scenario['name']}")
        if target_epic and target_epic not in work_items:
            continue
        if has_background:
            raise ValueError(f"Manual scenario cannot use Feature Background: {scenario['name']}")
        if scenario["keyword"] != "Scenario" or scenario.get("examples"):
            raise ValueError(f"Manual scenario must use Scenario without Examples: {scenario['name']}")
        match = re.search(r"\[([^\]]+)\]", scenario["name"])
        if not match:
            raise ValueError(f"Manual scenario title must contain an ID in brackets: {scenario['name']}")
        scenario_id = match.group(1)
        start = scenario["location"]["line"] - 1
        following = feature["children"][index + 1:]
        if following:
            next_node = next(iter(following[0].values()))
            boundaries = [next_node["location"]["line"]]
            boundaries.extend(tag["location"]["line"] for tag in next_node.get("tags", []))
            end = min(boundaries) - 1
        else:
            end = len(source_lines)
        gherkin = "\n".join(source_lines[start:end]).rstrip()
        test = {
            "type": "Test",
            "test_type": "Manual",
            "scenario_id": scenario_id,
            "summary": scenario["name"],
            "gherkin": gherkin,
            "steps": manual_steps(scenario),
        }
        for epic in work_items:
            if any(existing["scenario_id"] == scenario_id for existing in groups.get(epic, [])):
                raise ValueError(f"Duplicate manual scenario ID {scenario_id!r} for {epic}")
            groups.setdefault(epic, []).append(test)

    if not groups:
        return None
    return {
        "test_sets": [
            {"type": "Test Set", "qa_epic": epic, "summary": feature["name"],
             "tests": groups[epic]}
            for epic in sorted(groups)
        ],
    }


def review_report(result: dict, reference: dict | None = None) -> tuple[str, bool]:
    """Render source and proposed Xray fields, optionally comparing a transcription."""
    groups = result["test_sets"]
    tests = [test for group in groups for test in group["tests"]]
    reference_tests = reference["tests"] if reference else []
    matches = reference is None or len(tests) == len(reference_tests)
    lines = ["# Xray conversion review", "",
             f"Test Sets: {len(groups)} · Tests: {len(tests)} · Steps: "
             f"{sum(len(test['steps']) for test in tests)}", ""]
    if reference:
        lines += [f"Reference: {reference.get('note', 'supplied comparison data')}", "",
                  f"Test count: {'MATCH' if len(tests) == len(reference_tests) else 'DIFFERENT'}", ""]
    number = 0
    for group in groups:
        lines += [f"## Test Set: {group['summary']} ({group['qa_epic']})", ""]
        for test in group["tests"]:
            number += 1
            lines += [f"### Test {number}: {test['summary']}", ""]
            if "source" in test:
                origin = test["source"]
                lines += [f"Source: {origin['repository']} · {origin['path']} · {origin['commit']}", ""]
            lines += ["Source Gherkin:", "",
                      "```gherkin", test["gherkin"], "```", ""]
            reference_steps = (reference_tests[number - 1].get("steps", [])
                               if number <= len(reference_tests) else [])
            if reference and len(test["steps"]) != len(reference_steps):
                matches = False
                lines += [f"Step count: DIFFERENT ({len(test['steps'])} generated, "
                          f"{len(reference_steps)} in reference)", ""]
            for step_number, step in enumerate(test["steps"], 1):
                lines += [f"#### Xray step {step_number}", ""]
                original = (reference_steps[step_number - 1]
                            if step_number <= len(reference_steps) else None)
                for key, label in (("action", "Action"), ("data", "Data"),
                                   ("expected_result", "Expected Result")):
                    value = step[key]
                    lines += [f"**{label}**", "", "```text",
                              "\n".join(value) if isinstance(value, list) else value or "(empty)",
                              "```", ""]
                    if reference:
                        same = original is not None and value == original.get(key)
                        matches = matches and same
                        lines += [f"Screenshot transcription: {'MATCH' if same else 'DIFFERENT'}", ""]
    return "\n".join(lines), matches


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("feature", nargs="?", type=Path, help="Path to one .feature or .gherkin file")
    parser.add_argument("--release-repo", type=Path,
                        help="Collect active release sources from this pn-b2b-client checkout")
    parser.add_argument("--qa-epic", help="Limit release collection to one QA Epic")
    parser.add_argument("--source-repo", action="append", default=[], metavar="NAME=PATH",
                        help="Override a source checkout, for example qe_suit=/path/to/qe_suit")
    parser.add_argument("--format", choices=("json", "review"), default="json")
    parser.add_argument("--reference", type=Path, help="JSON transcription for review comparison")
    args = parser.parse_args()
    if (args.feature is None) == (args.release_repo is None):
        parser.error("provide either a .feature file or --release-repo")
    if args.feature and args.feature.suffix not in {".feature", ".gherkin"}:
        parser.error("input must be a .feature or .gherkin file")
    if args.reference and args.format != "review":
        parser.error("--reference requires --format review")
    if args.release_repo:
        from release_collection import collect_release

        paths = {}
        for override in args.source_repo:
            name, separator, path = override.partition("=")
            if not separator or not name or not path:
                parser.error("--source-repo requires NAME=PATH")
            paths[name] = Path(path)
        if args.reference:
            parser.error("--reference applies only to a single feature")
        result = collect_release(args.release_repo, args.qa_epic, paths)
    else:
        if args.qa_epic or args.source_repo:
            parser.error("--qa-epic and --source-repo require --release-repo")
        result = preview(args.feature.read_text(encoding="utf-8"))
    if result is None or not result["test_sets"]:
        print("No scenarios tagged @manual; no Test Sets or Tests to create.")
    else:
        if args.format == "review":
            reference = (json.loads(args.reference.read_text(encoding="utf-8"))
                         if args.reference else None)
            report, matches = review_report(result, reference)
            print(report)
            if not matches:
                raise SystemExit(1)
        else:
            print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
