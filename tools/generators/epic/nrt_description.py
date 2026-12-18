"""Render the limited Markdown used by the NRT-only Jira description."""

from pathlib import Path
import re

TEMPLATE = Path(__file__).with_name("templates") / "nrt-only.md"
NRT_STRATEGIES = {"NRT TA STANDARD", "NRT TM STANDARD", "NRT TA AD-HOC", "NRT TM AD-HOC"}
TOKEN = re.compile(r"(?<!{){{([a-z_]+)}}(?!})")


def resource_names(item):
    people = item.get("resources", [])
    if not isinstance(people, list):
        raise ValueError(f"{item['id']}: resources must be a list")
    names = []
    for person in people:
        name = person.get("name") if isinstance(person, dict) else None
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"{item['id']}: invalid resource name")
        names.append(name.strip())
    return ", ".join(names) or "Da assegnare"


def render(template, *, product, release, work_item, work_item_title, strategies, resources):
    """Parse template markup before binding values, so Jira and YAML data stay literal."""
    values = {"product": product, "release": release, "work_item": work_item,
              "work_item_title": work_item_title, "strategies": ", ".join(strategies),
              "resources": resources}
    blocks = []
    for number, line in enumerate(template.splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        error = f"{TEMPLATE.name}, line {number}"
        if line == "- {{strategies}}":
            for strategy in strategies:
                append_bullet(blocks, [{"type": "text", "text": strategy}])
            continue
        heading = re.fullmatch(r"(#{1,6}) (.+)", line)
        bullet = line.startswith("- ")
        text = heading[2] if heading else line.removeprefix("- ")
        if bullet and text.startswith("[ ] "):
            text = "☐ " + text[4:]
        if not heading and not bullet and line.startswith(("#", ">", "```", "---")):
            raise ValueError(f"{error}: unsupported Markdown block")
        parts = text.split("**")
        if len(parts) % 2 == 0:
            raise ValueError(f"{error}: unclosed bold text")
        content = []
        for index, part in enumerate(parts):
            if not part:
                continue
            remainder = TOKEN.sub("", part)
            if "{{" in remainder or "}}" in remainder:
                raise ValueError(f"{error}: malformed placeholder")
            try:
                value = TOKEN.sub(lambda match: values[match[1]], part)
            except KeyError as exc:
                raise ValueError(f"{error}: unknown placeholder {exc}") from exc
            node = {"type": "text", "text": value}
            if index % 2:
                node["marks"] = [{"type": "strong"}]
            content.append(node)
        if not content:
            raise ValueError(f"{error}: empty block")
        if heading:
            blocks.append({"type": "heading", "attrs": {"level": len(heading[1])}, "content": content})
        elif bullet:
            append_bullet(blocks, content)
        else:
            blocks.append({"type": "paragraph", "content": content})
    if not blocks:
        raise ValueError(f"{TEMPLATE.name}: empty template")
    return {"type": "doc", "version": 1, "content": blocks}


def append_bullet(blocks, content):
    if not blocks or blocks[-1]["type"] != "bulletList":
        blocks.append({"type": "bulletList", "content": []})
    blocks[-1]["content"].append({"type": "listItem",
                                 "content": [{"type": "paragraph", "content": content}]})
