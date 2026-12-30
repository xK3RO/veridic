import re
from pathlib import Path

from truth import read_lines

CHANGE = re.compile(r"\s*(?:case \d+: |default: )?(?:(?:var )?([\w.]+) = |update\(&([\w.]+))")


def block_kind(line):
    if line.strip() == "} else {":
        return "if"
    word = line.split()[0]
    return {"if": "if", "switch": "if", "for": "loop"}.get(word, "block")


def add_history(source, stop, names):
    # same program, plus a line after each change above // STOP that prints the new value
    lines = source.read_text().splitlines()
    copied = []
    blocks = []
    for number, line in enumerate(lines, 1):
        copied.append(line)
        if line.strip().startswith("}") and blocks:
            blocks.pop()
        if line.endswith("{"):
            blocks.append(block_kind(line))
        change = CHANGE.match(line)
        if change and number < stop:
            place = next((kind for kind in reversed(blocks) if kind != "block"), "line")
            changed = change[1] or change[2]
            for name in names:
                # changing a whole struct changes every field
                if name == changed or name.startswith(changed + "."):
                    copied.append(f'print("HISTORY", "{place}", "{name}", {name})')
    copy = Path("build") / f"{source.stem}_history.swift"
    copy.write_text("\n".join(copied) + "\n")
    return copy


def read_history(program):
    # variable name to a list of (place, value), oldest first
    history = {}
    for place, name, value in read_lines(program, "HISTORY", 3):
        history.setdefault(name, []).append((place, value))
    return history


def missed_change(steps, shown, same_value):
    # where the first change that the debugger missed is, or None if it isn't an old value
    old = [i for i, (_, value) in enumerate(steps[:-1]) if same_value(value, shown)]
    return steps[old[-1] + 1][0] if old else None
