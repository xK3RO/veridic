import subprocess
from pathlib import Path


def printed_copy(source):
    return Path("build") / f"{source.stem}_printed.swift"


def add_prints(source, line, names):
    # same program, plus one line above // STOP that prints every variable
    lines = source.read_text().splitlines()
    prints = "; ".join(f'print("TRUTH", "{name}", {name})' for name in names)
    lines.insert(line - 1, prints)
    copy = printed_copy(source)
    copy.write_text("\n".join(lines) + "\n")
    return copy


def read_lines(program, mark, count):
    # run the program and split every line that starts with this mark into count parts
    output = subprocess.check_output([str(program.resolve())], text=True)
    found = [line for line in output.splitlines() if line.startswith(mark + " ")]
    return [line.split(" ", count)[1:] for line in found]


def read_truth(program):
    values = {}
    for name, value in read_lines(program, "TRUTH", 2):
        # keep the first visit, because LLDB stops at the first one too
        values.setdefault(name, value)
    return values
