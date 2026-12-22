#!/usr/bin/env python3
"""Appends the stages a patch adds (the published calendar's "new_stages") to StageDatabase.py.

The names come from the patch notes, which do not always match the in-game name, and some fields are guesses,
so the result is meant for a pull request a human checks. Prints that PR's body.

    python .github/scripts/new_stages.py calendar.json hsr_automaton/types/StageDatabase.py
"""

import ast
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
IMG_DIR = REPO / "hsr_automaton" / ".img"
LINE_LENGTH = 120

# Published stage type -> (name in the game, loader in StageDatabase.py, image prefix)
SECTIONS = {
    "ornament_extraction": ("Ornament Extraction", "_LoadOrnamentExtraction", "Ornament"),
    "calyx_golden": ("Calyx (Golden)", "_LoadCalyxGold", "CalyxGold"),
    "calyx_crimson": ("Calyx (Crimson)", "_LoadCalyxCrimson", "CalyxCrimson"),
    "stagnant_shadow": ("Stagnant Shadow", "_LoadStagnantShadow", "Shadow"),
    "cavern_of_corrosion": ("Cavern of Corrosion", "_LoadCavernOfCorrosion", "Cavern"),
    "echo_of_war": ("Echo of War", "_LoadEchoOfWar", "Echo"),
}
# The notes do not give the group of these: the entry takes the one of the last stage in its section
GUESSED_GROUPS = ("calyx_golden", "stagnant_shadow")
# The Guide reads the ids of these as row numbers, and the game lists them by group
ROW_ORDER_IDS = ("calyx_crimson", "stagnant_shadow")


def _normalized(text):
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def _section_entries(source, loader):
    """([fields of each StageEntry the loader adds], the line the last one ends on)."""
    function = next(node for node in ast.walk(ast.parse(source))
                    if isinstance(node, ast.FunctionDef) and (node.name == loader))
    calls = [node for node in ast.walk(function)
             if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and (node.func.id == "StageEntry")]
    entries = [{field.arg: field.value.value for field in call.keywords if isinstance(field.value, ast.Constant)}
               for call in calls]
    return entries, max(call.end_lineno for call in calls)


def _full_name(entry):
    """The stage's name as the database builds it: a Crimson Calyx only has its Path and location."""
    return entry["name"] if ("name" in entry) else f"Bud of {entry['group']} ({entry['label']})"


def _known(entries, name):
    """The notes' name is already in the section: equal to, or part of, an existing stage name."""
    wanted = _normalized(name)
    return any(wanted in _normalized(_full_name(entry)) for entry in entries)


def _new_entry(stage_type, name, entries):
    """The fields of the stage's StageEntry, in the order its section writes them."""
    stage_id = max(entry["id"] for entry in entries) + 1
    fields = {"id": stage_id}
    bud, _, location = name.partition(": ")
    if stage_type == "calyx_crimson":
        fields |= {"group": bud.removeprefix("Bud of "), "label": location, "shortName": "", "ocrName": bud}
    elif stage_type == "calyx_golden":
        fields |= {"group": entries[-1]["group"], "name": f"{bud} ({location})", "shortName": "", "ocrName": bud}
    elif stage_type == "stagnant_shadow":
        fields |= {"group": entries[-1]["group"], "name": name, "shortName": "", "ocrName": name}
    else:
        short = name if (stage_type == "ornament_extraction") else ""
        fields |= {"name": name, "shortName": short, "ocrName": name}
    fields["image"] = f"{SECTIONS[stage_type][2]}-{stage_id:03d}"
    return fields


def entry_lines(fields):
    """The _Add call for these fields, wrapped as the rest of the file."""
    parts = [f"{key}={json.dumps(value, ensure_ascii=False)}" for key, value in fields.items()]
    parts.insert(1, "type=sType")
    opening = "        self._Add(StageEntry("
    lines = [opening + parts[0]]
    for index, part in enumerate(parts[1:], start=2):
        closing = "))" if (index == len(parts)) else ","
        if len(f"{lines[-1]}, {part}{closing}") <= LINE_LENGTH:
            lines[-1] += f", {part}"
        else:
            lines[-1] += ","
            lines.append((" " * len(opening)) + part)
    return "\n".join(lines) + "))\n"


def add_stages(source, stages):
    """Returns (new source, [(stage, fields) added])."""
    added = []
    for stage in stages:
        if stage["type"] not in SECTIONS:
            continue
        entries, last_line = _section_entries(source, SECTIONS[stage["type"]][1])
        if _known(entries, stage["name"]):
            continue
        fields = _new_entry(stage["type"], stage["name"], entries)
        lines = source.splitlines(keepends=True)
        lines.insert(last_line, entry_lines(fields))
        source = "".join(lines)
        added.append((stage, fields))
    return source, added


def _row(stage, fields, img_dir):
    group = fields.get("group", "")
    if stage["type"] in GUESSED_GROUPS:
        group += " (guessed)"
    short = f"`{fields['shortName']}`" if fields['shortName'] else "none"
    image = f"{fields['image']}.png"
    state = "present" if (img_dir / image).exists() else "missing"
    return (f"| {SECTIONS[stage['type']][0]} | {fields['id']} | {_full_name(fields)} | {group} | "
            f"{short} | `{fields['ocrName']}` | `{image}` {state} |")


def _checks(added):
    types = {stage["type"] for stage, _ in added}
    checks = ["Names match the game (the notes sometimes shorten them)",
              "Each ocrName is the text the Survival Index shows on that stage's row",
              ("Every image marked missing is in `hsr_automaton/.img`: nothing fetches them, and until then the app "
               "shows the stage without a picture and `test_EveryStageHasAnImageAndDescribesItself` fails")]
    if types.intersection(GUESSED_GROUPS):
        checks.append("Each group marked guessed is right: the notes do not give it, so it is only a copy of the "
                      "section's last one")
    if types.intersection(ROW_ORDER_IDS):
        checks.append("Crimson Calyx and Stagnant Shadow ids follow the rows in the game, where a new stage goes "
                      "inside its group. The new id is the next free one, so the Guide scrolls to the end of the list "
                      "and may not find it. Moving it means renumbering the stages below it, with their images; "
                      "presets saved with the old ids would then point at another stage")
    checks.append("No Golden Calyx is missing: the notes announce them as a series, without names, so they are "
                  "never added here")
    return "\n".join(f"- [ ] {check}" for check in checks)


def pr_body(version, added, img_dir=IMG_DIR):
    rows = "\n".join(_row(stage, fields, img_dir) for stage, fields in added)
    notes = "\n>\n".join(f"> {text}" for text in dict.fromkeys(stage["text"] for stage, _ in added))
    return (f"Stages added in version {version}, from the patch notes via the published calendar.\n\n"
            "| Type | id | Name | Group | shortName | ocrName | Image |\n|---|---|---|---|---|---|---|\n"
            f"{rows}\n\n"
            "The ocrName and shortName are guesses: they repeat the notes' name the way the other stages of the "
            "type do.\n\n"
            f"Before merging:\n{_checks(added)}\n\n"
            f"From the notes:\n\n{notes}\n")


def _read(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return handle.read()


def _write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def main():
    calendar_path, database_path = sys.argv[1], sys.argv[2]
    calendar = json.loads(_read(calendar_path))
    source, added = add_stages(_read(database_path), calendar.get("new_stages", []))
    if not added:
        return 0
    _write(database_path, source)
    print(pr_body(calendar["version"], added))
    return 0


if __name__ == "__main__":
    sys.exit(main())
