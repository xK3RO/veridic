import subprocess
import sys
from pathlib import Path

from truth import add_prints, read_truth
from verdict import verdict

# LLDB says where its own Python module lives
sys.path.append(subprocess.check_output(["lldb", "-P"], text=True).strip())
import lldb

LEVELS = ["-Onone", "-O"]


class CheckError(Exception):
    pass


def find_stop_line(source):
    lines = source.read_text().splitlines()
    marked = [n for n, line in enumerate(lines, 1) if "// STOP" in line]
    if len(marked) != 1:
        raise CheckError(f"{source} needs exactly one // STOP line, found {len(marked)}")
    return marked[0]


def compile_swift(source, level):
    Path("build").mkdir(exist_ok=True)
    program = Path("build") / (source.stem + level)
    command = ["swiftc", "-g", level, "-suppress-warnings", str(source), "-o", str(program)]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        raise CheckError(f"{source} did not compile:\n{result.stderr}")
    return program


def collect(variable, name, values):
    missing = variable.GetError().Fail()
    shown = variable.GetSummary() or variable.GetValue()
    if shown and not missing:
        values[name] = shown
        return
    if missing:
        values[name] = None
    # a struct has no value of its own, so read each field as name.field
    for field in variable:
        collect(field, f"{name}.{field.GetName()}", values)


def read_variables(debugger, program, source, line):
    target = debugger.CreateTarget(str(program))
    breakpoint = target.BreakpointCreateByLocation(source.name, line)
    if breakpoint.GetNumLocations() == 0:
        raise CheckError(f"LLDB found no code for line {line} in {program}")

    process = target.LaunchSimple(None, None, str(Path.cwd()))
    if not process or process.GetState() != lldb.eStateStopped:
        raise CheckError(f"{program} did not stop at line {line}")

    thread = next((t for t in process if t.GetStopReason() == lldb.eStopReasonBreakpoint), None)
    if thread is None:
        raise CheckError(f"{program} stopped, but not at the breakpoint")
    frame = thread.GetFrameAtIndex(0)
    if frame.GetLineEntry().GetLine() != line:
        raise CheckError(f"{program} stopped at line {frame.GetLineEntry().GetLine()}, not {line}")

    values = {}
    # arguments yes, locals yes, statics no, only what is in scope yes
    for variable in frame.GetVariables(True, True, False, True):
        collect(variable, variable.GetName(), values)
    process.Kill()
    debugger.DeleteTarget(target)
    return values


def make_debugger():
    debugger = lldb.SBDebugger.Create()
    debugger.SetAsync(False)
    # otherwise every -O program prints a warning
    debugger.HandleCommand("settings set target.process.optimization-warnings false")
    return debugger


def check(debugger, source):
    # returns a list of (build, variable, real, shown, verdict)
    line = find_stop_line(source)
    programs = {f"plain {level}": compile_swift(source, level) for level in LEVELS}
    # the plain -Onone build tells us which variables exist
    names = read_variables(debugger, programs["plain -Onone"], source, line)
    printed = add_prints(source, line, names)
    programs.update({f"print {level}": compile_swift(printed, level) for level in LEVELS})

    truth = read_truth(programs["print -Onone"])
    if read_truth(programs["print -O"]) != truth:
        raise CheckError("The two builds print different values, so the compiler is suspect, not LLDB")
    if set(truth) != set(names):
        raise CheckError(f"No printed value for: {', '.join(set(names) - set(truth))}")

    rows = []
    for build, program in programs.items():
        file = printed if build.startswith("print") else source
        shown = read_variables(debugger, program, file, find_stop_line(file))
        for name, real in truth.items():
            value = shown.get(name)
            rows.append((build, name, real, value, verdict(real, value)))
    return rows


def print_totals(rows):
    for build in dict.fromkeys(row[0] for row in rows):
        results = [row[4] for row in rows if row[0] == build]
        counts = [f"{results.count(kind)} {kind}" for kind in ("same", "missing", "WRONG")]
        print(f"{build:<14}" + ", ".join(counts))


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: compare.py program.swift")
    source = Path(sys.argv[1])
    debugger = make_debugger()
    print(debugger.GetVersionString())
    try:
        rows = check(debugger, source)
    except CheckError as error:
        sys.exit(str(error))

    print(f"\n{source} line {find_stop_line(source)}")
    print(f"{'build':<14}{'variable':<12}{'real':<24}{'LLDB':<24}verdict")
    for build, name, real, value, result in rows:
        print(f"{build:<14}{name:<12}{real:<24}{str(value):<24}{result}")
    print()
    print_totals(rows)


if __name__ == "__main__":
    main()
