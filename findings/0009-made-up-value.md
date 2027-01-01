# The debugger shows a made-up number for an unused argument's results

Status: reported as [swiftlang/swift#95912](https://github.com/swiftlang/swift/issues/95912), not confirmed by Swift developers yet. In the nightly builds of Swift 6.5 and 6.6-dev from December 30, 2026, but not in Swift 6.4.4. No matching issue was found in swiftlang/swift on that day.

## Example

```swift
@inline(never) func work(_ a: Int, _ b: Int) -> Int {
    let half = Double(a) / 2
    let rest = a % 5
    checkpoint(b)
    return b &+ 1
}
```

The full program is `findings/0009-made-up-value.swift`. From the repo's folder:

```
mkdir -p build
swiftc -g -O findings/0009-made-up-value.swift -o build/made-up
lldb -b -o 'b 0009-made-up-value.swift:8' -o run -o 'frame variable half rest' build/made-up
```

`a` is 27, so `half` is 13.5 and `rest` is 2. LLDB shows NaN and 0. For `a` itself it says that there is no value, which is honest.

| Compiler | Debugger | `-Onone` | `-O` | `-Osize` |
|---|---|---|---|---|
| Swift 6.4.4 | LLDB 21.0.0 | 13.5 and 2 | not available | not available |
| Swift 6.5-dev | LLDB 23.0.0 | 13.5 and 2 | **NaN and 0** | not available |
| Swift 6.6-dev | LLDB 23.0.0 | 13.5 and 2 | **NaN and 0** | not available |

"Not available" is honest. The same program in C (`findings/0009-made-up-value.c`), with clang 23.0.0 and `-O2`, is honest too. All on Ubuntu 24.04, x86_64. Not tested on a Mac.

## Cause

The debugger isn't at fault. The compiler writes NaN and 0 into the debug info as if they were known values.

1. The optimizer deletes `half`, because nothing uses it, and leaves a record of how to work it out from `a`. Newer versions of Swift can keep more of these records (`transform` in the output of `-emit-sil`).
2. `a` isn't used for anything else, so the compiler makes a version of `work` that doesn't take it. In the record, `undef` replaces `a`, which stands for a value nobody knows:

   ```
   debug_value (), let, name "half", transform {
     bb0:
       %0 = float_literal $Builtin.FPIEEE64, 0x4000000000000000 // 2
       %1 = builtin "fdiv_FPIEEE64"(undef : $Builtin.FPIEEE64, %0)
   ```

3. When Swift hands the record to LLVM, LLVM works out what it can right away. It is allowed to pick any result for a calculation with `undef`, and picks NaN for the division and 0 for the remainder. The output of `-emit-irgen` has `#dbg_value(double +qnan, ...)` and `#dbg_value(i64 0, ...)`.

That freedom is fine for code, but a record for the debugger should say that the value is unknown. The step that turns the record into LLVM's form is `visitDebugValueInst` in `lib/IRGen/IRGenSIL.cpp`.

[swiftlang/swift#91886](https://github.com/swiftlang/swift/pull/91886), merged in September 2026, may have started this. It keeps more records with two inputs, and leaves an `undef` when an input goes away. That is a guess from its description, since builds from just before and after it weren't compared.

## How it was found

`sweep.py 0 50` shows NaN or 0 for a value that is really something else in 9 of the 50 programs on 6.6-dev, and in none of them on 6.4.4. In all 9, the debug info has the wrong number as a constant, like here. `sweep.py` now says so with the label "fixed number in the debug info". The example was written by hand after reading those programs.
