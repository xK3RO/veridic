import subprocess
import sys
from pathlib import Path

from truth import add_prints, read_truth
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

    # the plain -Onone build tells us which variables exist
    programs = {f"plain {level}": compile_swift(source, level) for level in LEVELS}
    names = read_variables(debugger, programs["plain -Onone"], source, line)
    printed = add_prints(source, line, names)
    programs.update({f"print {level}": compile_swift(printed, level) for level in LEVELS})

    truth = read_truth(programs["print -Onone"])
    if read_truth(programs["print -O"]) != truth:
        sys.exit("The two builds print different values, so the compiler is suspect, not LLDB")
    if set(truth) != set(names):
        sys.exit(f"No printed value for: {', '.join(set(names) - set(truth))}")

    print(f"\n{source} line {line}")
    print(f"{'build':<14}{'variable':<12}{'real':<12}{'LLDB':<12}verdict")
    totals = []
    for build, program in programs.items():
        file = printed if build.startswith("print") else source
        shown = read_variables(debugger, program, file, find_stop_line(file))
        counts = {"same": 0, "missing": 0, "WRONG": 0}
        for name, real in truth.items():
            result = verdict(real, shown.get(name))
            counts[result] += 1
            print(f"{build:<14}{name:<12}{real:<12}{str(shown.get(name)):<12}{result}")
        totals.append((build, counts))

    print()
    for build, counts in totals:
        print(f"{build:<14}" + ", ".join(f"{n} {result}" for result, n in counts.items()))


if __name__ == "__main__":
    main()
