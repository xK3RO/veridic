import shutil
import sys
from pathlib import Path

from compare import CheckError, check, make_debugger
from shrink import shrink


def wrong_values(debugger, source):
    try:
        rows = check(debugger, source)
    except CheckError:
        # a version that doesn't compile or doesn't stop is no use
        return {}
    return {(row[0], row[1]): row for row in rows if row[4] == "WRONG"}


def delete_tries(name):
    for path in Path("build").glob(f"{name}_try*"):
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit("usage: reduce.py program.swift [variable]")
    source = Path(sys.argv[1])
    debugger = make_debugger()
    print(debugger.GetVersionString())

    wrong = wrong_values(debugger, source)
    if len(sys.argv) == 3:
        wrong = {target: row for target, row in wrong.items() if target[1] == sys.argv[2]}
    if not wrong:
        sys.exit(f"{source} has no such WRONG value, so there is nothing to shrink")
    target = next(iter(wrong))
    print(f"shrinking while {target[0]} {target[1]} stays WRONG, this takes a few minutes")

    tries = 0

    def still_wrong(lines):
        nonlocal tries
        tries += 1
        # a new name each time, so LLDB never reuses an old build
        candidate = Path("build") / f"{source.stem}_try{tries}.swift"
        candidate.write_text("\n".join(lines) + "\n")
        return target in wrong_values(debugger, candidate)

    before = source.read_text().splitlines()
    after = shrink(before, still_wrong)
    small = Path("build") / f"{source.stem}_small.swift"
    small.write_text("\n".join(after) + "\n")
    delete_tries(source.stem)

    build, name, real, value, *_ = wrong_values(debugger, small)[target]
    print(f"{len(before)} lines down to {len(after)} in {tries} tries, saved as {small}\n")
    print(small.read_text())
    print(f"{build} {name}: real {real}, LLDB {value}")


if __name__ == "__main__":
    main()
