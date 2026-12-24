import subprocess
from pathlib import Path


def add_prints(source, line, names):
    # same program, plus one line above // STOP that prints every variable
    lines = source.read_text().splitlines()
    prints = "; ".join(f'print("TRUTH", "{name}", {name})' for name in names)
    lines.insert(line - 1, prints)
    copy = Path("build") / f"{source.stem}_printed.swift"
    copy.write_text("\n".join(lines) + "\n")
    return copy


def read_truth(program):
    output = subprocess.check_output([str(program.resolve())], text=True)
    values = {}
    for line in output.splitlines():
        if line.startswith("TRUTH "):
            _, name, value = line.split(" ", 2)
            # keep the first visit, because LLDB stops at the first one too
            values.setdefault(name, value)
    return values
