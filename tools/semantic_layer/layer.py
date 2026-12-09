"""Build the coverage inventory from local source snapshots."""

import argparse
import fcntl
import json
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path

import yaml


HTTP_METHODS = {"get", "put", "post", "delete", "options", "head", "patch", "trace"}
DOCUMENT_EXTENSIONS = {".md", ".mdx", ".html", ".htm", ".rst", ".adoc", ".txt"}


def read_mapping(path):
    with path.open(encoding="utf-8") as stream:
        data = yaml.safe_load(stream)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a YAML or JSON mapping")
    return data


def pointer_token(value):
    return value.replace("~", "~0").replace("/", "~1")


def openapi_units(path):
    spec = read_mapping(path)
    if not isinstance(spec.get("openapi"), str):
        raise ValueError(f"{path}: expected an OpenAPI 3 document")
    if not spec["openapi"].startswith("3."):
        raise ValueError(f"{path}: only OpenAPI 3 is supported")
    for route, item in spec.get("paths", {}).items():
        if not route.startswith("/"):
            continue
        if "$ref" in item:
            raise ValueError(f"{path}: bundle the path item reference for {route}")
        for method in HTTP_METHODS.intersection(item):
            yield "operation", f"/paths/{pointer_token(route)}/{method}"
    for name in spec.get("components", {}).get("schemas", {}):
        yield "schema", f"/components/schemas/{pointer_token(name)}"


def file_units(path, kind):
    if path.is_file():
        files = [path]
    elif path.is_dir():
        files = [
            entry
            for entry in path.rglob("*")
            if entry.is_file()
            and not entry.is_symlink()
            and not any(part.startswith(".") for part in entry.relative_to(path).parts)
        ]
    else:
        raise FileNotFoundError(path)

    if kind == "documentation":
        files = [entry for entry in files if entry.suffix.lower() in DOCUMENT_EXTENSIONS]
    for entry in files:
        locator = entry.relative_to(path).as_posix() if path.is_dir() else entry.name
        yield ("page" if kind == "documentation" else "file"), locator


def source_coverage(source, base):
    source_id = source["id"]
    kind = source["kind"]
    if kind not in {"openapi", "documentation", "github"}:
        raise ValueError(f"{source_id}: unsupported source kind {kind!r}")
    record = {"id": source_id, "kind": kind, "revision": source.get("revision")}
    location = source.get("path")
    if location:
        snapshot = base / location
        if snapshot.exists():
            units = sorted(openapi_units(snapshot) if kind == "openapi" else file_units(snapshot, kind))
            record["status"] = "inventoried"
            return record, [
                {
                    "id": f"{source_id}:{unit_kind}:{locator}",
                    "source": source_id,
                    "revision": source.get("revision"),
                    "kind": unit_kind,
                    "locator": locator,
                    "status": "pending",
                    "outcome": None,
                    "model_refs": [],
                    "open_questions": [],
                }
                for unit_kind, locator in units
            ]
    record.update(status="blocked", reason="Local snapshot unavailable")
    return record, []


def extract(config_path):
    config = read_mapping(config_path)
    base = config_path.parent
    sources = config["sources"]
    if not isinstance(sources, list) or not sources:
        raise ValueError("sources must be a non-empty list")
    ids = [source["id"] for source in sources]
    if any(not isinstance(source_id, str) or not source_id or ":" in source_id for source_id in ids):
        raise ValueError("Each source id must be a non-empty string without colons")
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate source ids")

    coverage = {"service": config["service"], "sources": [], "units": []}
    for source in sorted(sources, key=lambda source: source["id"]):
        record, units = source_coverage(source, base)
        coverage["sources"].append(record)
        coverage["units"].extend(units)

    output = config.get("output", {})
    if "coverage" in output:
        destination = base / output["coverage"]
    elif "inventory" in output:
        destination = (base / output["inventory"]).with_name("coverage.json")
    else:
        destination = base / "coverage.json"
    with coverage_lock(destination):
        if destination.exists():
            previous = json.loads(destination.read_text(encoding="utf-8"))
            if any(unit["status"] != "pending" for unit in previous["units"]):
                raise ValueError(f"{destination}: existing coverage contains analysis results")
        write_coverage(destination, coverage)
    return destination


@contextmanager
def coverage_lock(destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.with_name(destination.name + ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def write_coverage(destination, coverage):
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=destination.parent, delete=False
    ) as stream:
        temporary = Path(stream.name)
        try:
            json.dump(coverage, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.close()
            os.replace(temporary, destination)
        finally:
            temporary.unlink(missing_ok=True)


def string_list(result, field):
    values = result.get(field, [])
    if not isinstance(values, list) or any(
        not isinstance(value, str) or not value.strip() for value in values
    ):
        raise ValueError(f"{field} must be a list of non-empty strings")
    return values


def record_result(destination, result_path):
    result = json.loads(result_path.read_text(encoding="utf-8"))
    outcome = result["outcome"]
    if outcome not in ("modeled", "no_relevant_information", "open_question"):
        raise ValueError(f"Unknown analysis outcome: {outcome!r}")
    evidence = string_list(result, "evidence")
    model_refs = string_list(result, "model_refs")
    questions = string_list(result, "open_questions")
    if outcome == "modeled" and not (evidence and model_refs):
        raise ValueError("modeled requires evidence and model_refs")
    if outcome == "open_question" and not (evidence and questions):
        raise ValueError("open_question requires evidence and open_questions")
    if outcome == "no_relevant_information" and (model_refs or questions):
        raise ValueError("no_relevant_information cannot include model_refs or open_questions")

    update = {
        "status": "examined",
        "outcome": outcome,
        "evidence": evidence,
        "model_refs": model_refs,
        "open_questions": questions,
    }
    unit_id = result["unit_id"]
    with coverage_lock(destination):
        coverage = json.loads(destination.read_text(encoding="utf-8"))
        unit = next((entry for entry in coverage["units"] if entry["id"] == unit_id), None)
        if unit is None:
            raise ValueError(f"Unknown coverage unit: {unit_id!r}")
        if unit["status"] != "pending":
            if all(unit.get(key) == value for key, value in update.items()):
                return destination
            raise ValueError(f"Coverage unit is not pending: {unit_id!r}")
        unit.update(update)
        write_coverage(destination, coverage)
    return destination



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    extract_command = commands.add_parser("extract", help="inventory local sources")
    extract_command.add_argument("--config", type=Path, required=True)
    record_command = commands.add_parser("record-result", help="record a local analysis result")
    record_command.add_argument("--coverage", type=Path, required=True)
    record_command.add_argument("--result", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "extract":
            print(extract(args.config))
        else:
            print(record_result(args.coverage, args.result))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, yaml.YAMLError) as error:
        parser.exit(1, f"{args.command}: {error}\n")


if __name__ == "__main__":
    main()
