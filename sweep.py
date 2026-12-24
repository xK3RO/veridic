import sys
from pathlib import Path

from compare import CheckError, check, make_debugger, print_totals
from generate import EXTRAS, generate


def main():
    extras = sys.argv[3:]
    if len(sys.argv) < 3 or not set(extras) <= set(EXTRAS):
        sys.exit(f"usage: sweep.py first_seed how_many [{' '.join(EXTRAS)}]")
    first, count = int(sys.argv[1]), int(sys.argv[2])
    debugger = make_debugger()
    print(debugger.GetVersionString())
    Path("build").mkdir(exist_ok=True)

    all_rows = []
    skipped = 0
    for seed in range(first, first + count):
        source = Path("build") / ("_".join([f"seed{seed}", *extras]) + ".swift")
        source.write_text(generate(seed, extras))
        try:
            rows = check(debugger, source)
        except CheckError as error:
            skipped += 1
            print(f"seed {seed}: skipped, {error}")
            continue
        all_rows += rows
        wrong = [row for row in rows if row[4] == "WRONG"]
        print(f"seed {seed}: {len(wrong)} WRONG", flush=True)
        for build, name, real, value, _ in wrong:
            print(f"    {build} {name}: real {real}, LLDB {value}")

    print(f"\n{count - skipped} programs checked, {skipped} skipped")
    print_totals(all_rows)


if __name__ == "__main__":
    main()
