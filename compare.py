import subprocess
import sys
from pathlib import Path

from verdict import verdict

# LLDB says where its own Python module lives
sys.path.append(subprocess.check_output(["lldb", "-P"], text=True).strip())
import lldb

LEVELS = ["-Onone", "-O"]


def find_stop_line(source):
    lines = source.read_text().splitlines()
    marked = [n for n, line in enumerate(lines, 1) if "// STOP" in line]
    if len(marked) != 1:
        sys.exit(f"{source} needs exactly one // STOP line, found {len(marked)}")
    return marked[0]


def compile_swift(source, level):
    Path("build").mkdir(exist_ok=True)
    program = Path("build") / (source.stem + level)
    command = ["swiftc", "-g", level, "-suppress-warnings", str(source), "-o", str(program)]
    subprocess.run(command, check=True)
    return program


def read_variables(debugger, program, source, line):
    target = debugger.CreateTarget(str(program))
    breakpoint = target.BreakpointCreateByLocation(source.name, line)
    if breakpoint.GetNumLocations() == 0:
        sys.exit(f"LLDB found no code for line {line} in {program}")

    process = target.LaunchSimple(None, None, str(Path.cwd()))
    if not process or process.GetState() != lldb.eStateStopped:
        sys.exit(f"{program} did not stop at line {line}")

    thread = next((t for t in process if t.GetStopReason() == lldb.eStopReasonBreakpoint), None)
    if thread is None:
        sys.exit(f"{program} stopped, but not at the breakpoint")
    frame = thread.GetFrameAtIndex(0)
    if frame.GetLineEntry().GetLine() != line:
        sys.exit(f"{program} stopped at line {frame.GetLineEntry().GetLine()}, not {line}")

    values = {}
    # arguments yes, locals yes, statics no, only what is in scope yes
    for variable in frame.GetVariables(True, True, False, True):
        if variable.GetError().Fail():
            values[variable.GetName()] = None
        else:
            values[variable.GetName()] = variable.GetSummary() or variable.GetValue()
    process.Kill()
    return values


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: compare.py program.swift")
    source = Path(sys.argv[1])
    line = find_stop_line(source)

    debugger = lldb.SBDebugger.Create()
    debugger.SetAsync(False)
    print(debugger.GetVersionString())

    real, shown = [
        read_variables(debugger, compile_swift(source, level), source, line)
        for level in LEVELS
    ]

    print(f"\n{source} line {line}")
    print(f"{'variable':<12}{'-Onone':<12}{'-O':<12}verdict")
    counts = {"same": 0, "missing": 0, "WRONG": 0}
    for name, value in real.items():
        result = verdict(value, shown.get(name))
        counts[result] += 1
        print(f"{name:<12}{str(value):<12}{str(shown.get(name)):<12}{result}")
    print("\n" + ", ".join(f"{count} {result}" for result, count in counts.items()))


if __name__ == "__main__":
    main()
