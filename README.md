# Veridic

Finds debuggers that show wrong values.

When a compiler optimizes a program, it leaves notes so the debugger can still find each variable. If a note is wrong, the debugger shows a wrong value as if it were right. Veridic looks for that.

## What works today

Veridic makes small random Swift programs from a seed, so any run can be repeated. It builds each one with `-Onone` and `-O`. It also makes a copy that prints its own variables, because printing a value can change how the compiler optimizes it. The printed values are the real ones.

For each program, LLDB stops the four builds at the line marked `// STOP`, and Veridic checks every variable:

- **same**: LLDB shows the real value
- **missing**: LLDB says it has no value, which is honest
- **undescribed**: the debug info leaves these bytes out, but LLDB shows 0 for them. This is a known LLDB bug, [llvm/llvm-project#42471](https://github.com/llvm/llvm-project/issues/42471), so it's counted on its own
- **comparison**: LLDB has to compare two numbers to work out the value, and gets it wrong when one is negative. This is a known LLDB bug too, see [finding 0004](findings/0004-negative-comparison.md)
- **WRONG**: LLDB shows a different value

Each WRONG also says whether LLDB shows an old value of that variable. Veridic makes one more copy that prints a variable every time it changes, so it can tell which change the debugger missed:

- **if**: a change inside an `if`, like [finding 0001](findings/0001-stale-value-after-if.md), or [finding 0007](findings/0007-old-value-in-memory.md) if a function changes the variable too
- **loop**: a change inside a loop, like [finding 0002](findings/0002-stale-value-after-unused-loop.md)
- **line**: a change outside both, like [finding 0003](findings/0003-stale-field-after-call.md), or [finding 0008](findings/0008-old-value-after-unused-change.md) or [0010](findings/0010-old-value-from-argument.md) if nothing uses the new value

If it isn't an old value but the right number with a minus too many or too few, the label is **wrong sign**, like [finding 0006](findings/0006-wrong-sign.md).

Veridic also builds the program with a setting that makes LLVM keep track of variables in another way. If that gets rid of an old value, the label adds **swapped records**, like [finding 0010](findings/0010-old-value-from-argument.md).

If the debug info has the wrong number itself, instead of a place to read it from, the label is **fixed number in the debug info**. In Swift 6.5 and 6.6-dev that is often a number the compiler made up, like [finding 0009](findings/0009-made-up-value.md).

Otherwise, Veridic builds the program again and tells the compiler not to save two variables in the same place on the stack. If the wrong value is gone then, the label is **shared stack slot**, like [finding 0005](findings/0005-shared-stack-slot.md).

If it isn't that either, Veridic tries the other way of keeping track of variables here too. If the wrong value is gone, the label is **register used again**, like [finding 0011](findings/0011-register-used-again.md).

If none of these fit, the label is **not an old value**.

This only sorts the results. Two values with the same label can still have different causes.

A WRONG is a lead, not a confirmed bug. Each one needs a check by hand and a search for existing reports.

It handles `Int`, `Bool`, `Double` and `Float` variables, structs and tuples made of them, optionals, simple enums and smaller whole numbers such as `UInt8`. Each field is checked separately, as `p.x` or `q.0`.

## Run it

On a Mac, you need Xcode or its command line tools.

```
xcrun python3 sweep.py 0 20
xcrun python3 compare.py programs/first.swift
xcrun python3 -m unittest
```

On Linux, or to try the Linux version of Swift, use Docker. LLDB needs `--privileged` to run programs inside a container:

```
docker build -t veridic .
docker run --rm --privileged -v "$PWD":/veridic veridic python3 sweep.py 0 20
```

To try a version of Swift that isn't out yet, name another [image](https://hub.docker.com/r/swiftlang/swift/tags):

```
docker build -t veridic-main --build-arg IMAGE=swiftlang/swift:nightly-main-noble .
```

Then use `veridic-main` in the second command. Run the same seeds on both, because a bug that is only in the newer one can still be fixed before it comes out.

Results can differ between a Mac and Linux, so say which one a finding came from.

`sweep.py 0 20` checks seeds 0 to 19 and leaves each program in `build/`, so `compare.py build/seed12.swift` shows seed 12 in full.

Structs, optionals, enums, other number sizes, `Float`, tuples, more subtraction (`minus`), `else` and `switch` (`branches`) and variables passed to a function that changes them (`inout`) are off by default, so old seeds keep giving the same program. Add the ones you want:

```
xcrun python3 sweep.py 0 20 structs optionals enums sizes floats tuples minus branches inout
```

These programs are saved with longer names, such as `build/seed12_structs_optionals_enums_sizes_floats_tuples_minus_branches_inout.swift`.

If a seed has a WRONG value, `reduce.py build/seed12.swift` shrinks that program. It removes lines and blocks for as long as the same variable stays WRONG, and saves the result as `build/seed12_small.swift`. If the program has several WRONG values, add the name of the one to keep, such as `reduce.py build/seed12.swift v5`.

## Earlier work

Debug² ([Who is Debugging the Debuggers?](https://arxiv.org/pdf/2011.13994)) compared optimized and unoptimized runs for C and Rust. Veridic applies that idea to Swift.
