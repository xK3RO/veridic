import subprocess
import sys
from pathlib import Path

from coverage import find_locations, known_problem
from history import add_history, missed_change, read_history
from truth import add_prints, printed_copy, read_truth
from verdict import same_value, shortest_float, verdict, wrong_sign

# LLDB says where its own Python module lives
sys.path.append(subprocess.check_output(["lldb", "-P"], text=True).strip())
import lldb

LEVELS = ["-Onone", "-O"]
# stops LLVM from saving two variables in the same place on the stack
OWN_SLOTS = ["-Xllvm", "-no-stack-slot-sharing"]
# follows variables by instruction instead of by register, which findings 0010 and 0011 need
BY_INSTRUCTION = ["-Xllvm", "-experimental-debug-variable-locations=true"]
VERDICTS = ["same", "missing", "undescribed", "comparison", "WRONG"]
FLOATS = ["Swift.Float", "Swift.Optional<Swift.Float>", "Swift.Float?"]


class CheckError(Exception):
    pass


def find_stop_line(source):
    lines = source.read_text().splitlines()
    marked = [n for n, line in enumerate(lines, 1) if "// STOP" in line]
    if len(marked) != 1:
        raise CheckError(f"{source} needs exactly one // STOP line, found {len(marked)}")
    return marked[0]


def compile_swift(source, level, options=()):
    Path("build").mkdir(exist_ok=True)
    program = Path("build") / (source.stem + level + "".join(options))
    command = ["swiftc", "-g", level, *options, "-suppress-warnings", str(source), "-o", str(program)]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        raise CheckError(f"{source} did not compile:\n{result.stderr}")
    return program


def read_locations(debugger, frame):
    result = lldb.SBCommandReturnObject()
    command = f"image lookup -v --address {frame.GetPC()}"
    debugger.GetCommandInterpreter().HandleCommand(command, result)
    return find_locations(result.GetOutput() or "")


def collect(variable, name, location, start, values, known):
    size = variable.GetByteSize()
    missing = variable.GetError().Fail()
    shown = variable.GetSummary() or variable.GetValue()
    if shown and not missing:
        if variable.GetTypeName() in FLOATS:
            shown = shortest_float(shown)
        values[name] = shown
        known[name] = known_problem(location, start, size)
        return
    if missing:
        values[name] = None
    # a struct has no value of its own, so read each field as name.field
    for field in variable:
        width = field.GetByteSize()
        if width:
            # a field starts at the next multiple of its own size
            start = -(-start // width) * width
        collect(field, f"{name}.{field.GetName()}", location, start, values, known)
        start += width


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
    known = {}
    locations = read_locations(debugger, frame)
    # arguments yes, locals yes, statics no, only what is in scope yes
    for variable in frame.GetVariables(True, True, False, True):
        name = variable.GetName()
        collect(variable, name, locations.get(name, ""), 0, values, known)
    process.Kill()
    debugger.DeleteTarget(target)
    return values, known


def make_debugger():
    debugger = lldb.SBDebugger.Create()
    debugger.SetAsync(False)
    # otherwise every -O program prints a warning
    debugger.HandleCommand("settings set target.process.optimization-warnings false")
    return debugger


def check(debugger, source):
    # returns a list of (build, variable, real, shown, verdict, known problem)
    line = find_stop_line(source)
    programs = {f"plain {level}": compile_swift(source, level) for level in LEVELS}
    # the plain -Onone build tells us which variables exist
    names, _ = read_variables(debugger, programs["plain -Onone"], source, line)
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
        shown, known = read_variables(debugger, program, file, find_stop_line(file))
        for name, real in truth.items():
            value = shown.get(name)
            rows.append((build, name, real, value, verdict(real, value, known.get(name)), known.get(name)))
    return rows


def goes_away(debugger, source, build, name, value, options):
    # True if LLDB stops showing the wrong value when the program is built with these options
    file = printed_copy(source) if build.startswith("print") else source
    try:
        program = compile_swift(file, build.split()[1], options)
        shown, _ = read_variables(debugger, program, file, find_stop_line(file))
    except CheckError:
        return False
    return name in shown and shown[name] != value


def explain_wrong(debugger, source, rows):
    # one line of text for every WRONG row, saying whether LLDB shows an old value
    wrong = [row for row in rows if row[4] == "WRONG"]
    if not wrong:
        return []
    names = {row[1] for row in rows}
    copy = add_history(source, find_stop_line(source), sorted(names))
    history = read_history(compile_swift(copy, "-Onone"))
    notes = []
    for build, name, real, value, _, known in wrong:
        place = missed_change(history.get(name, []), value, same_value)
        if place:
            note = f"old value, missed a change in: {place}"
            if goes_away(debugger, source, build, name, value, BY_INSTRUCTION):
                note += ", swapped records"
        elif wrong_sign(real, value):
            note = "wrong sign"
        elif known == "constant":
            note = "fixed number in the debug info"
        elif goes_away(debugger, source, build, name, value, OWN_SLOTS):
            note = "shared stack slot"
        elif goes_away(debugger, source, build, name, value, BY_INSTRUCTION):
            note = "register used again"
        else:
            note = "not an old value"
        notes.append(f"{build} {name}: real {real}, LLDB {value} ({note})")
    return notes


def print_totals(rows):
    for build in dict.fromkeys(row[0] for row in rows):
        results = [row[4] for row in rows if row[0] == build]
        counts = [f"{results.count(kind)} {kind}" for kind in VERDICTS]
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
    for build, name, real, value, result, _ in rows:
        print(f"{build:<14}{name:<12}{real:<24}{str(value):<24}{result}")
    print()
    for note in explain_wrong(debugger, source, rows):
        print(note)
    print_totals(rows)


if __name__ == "__main__":
    main()
