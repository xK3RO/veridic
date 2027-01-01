# The debugger shows a variable's value from before its last change

Status: in Swift 6.4.4, and already fixed in Swift 6.6-dev. No report is needed. The fix is probably [swiftlang/swift#92599](https://github.com/swiftlang/swift/pull/92599), "Kill unsalvageable values", which was merged on October 13, 2026. That is a guess from its description, since builds from just before and after it weren't compared.

## Example

```swift
@inline(never) func work(_ a: Int, _ b: Int) -> Int {
    var u = a
    update(&u, b)
    let half = u / 2
    u = a ^ b
    checkpoint()
    return half
}
```

The full program is `findings/0008-old-value-after-unused-change.swift`. From the repo's folder:

```
mkdir -p build
swiftc -g -O findings/0008-old-value-after-unused-change.swift -o build/unused
lldb -b -o 'b 0008-old-value-after-unused-change.swift:14' -o run -o 'frame variable u' build/unused
```

`a` is 1 and `b` is 99, so `u` is 98 when the program stops. LLDB can show 100, the value that `update` left behind.

| Compiler | Debugger | `-Onone` | `-O` | `-Osize` |
|---|---|---|---|---|
| Swift 6.4.4 | LLDB 21.0.0 | 98 | **100** | not available |
| Swift 6.6-dev | LLDB 23.0.0 | 98 | not available | not available |

"Not available" is honest. The same program in C, with clang 21.0.0 and `-O2`, is honest too. All on Ubuntu 24.04, x86_64. Not tested on a Mac.

## Cause

Nothing uses the last value of `u`, so the compiler removes the work, in two steps. To see them, add `-Xllvm -sil-print-all`:

1. `DeadStoreElimination` deletes the write to `u`, and leaves a record in its place that says `u` is now `a ^ b`.
2. `SILCombine` deletes `a ^ b`, because only that record needed it. The record goes with it.

After that, the only thing left about `u` is that it lives in memory, and the memory still has the old value. In 6.6-dev, step 2 keeps a record that says how to work out `a ^ b` from `a` and `b`.

[Finding 0007](0007-old-value-in-memory.md) also reads an old value from memory, but there the new value is used, LLVM deletes the write, and 6.6-dev still does it.

[Finding 0010](0010-old-value-from-argument.md) looks the same, but has another cause and isn't fixed.

## How it was found

`sweep.py 30 30 inout` flagged seed 36, and `sweep.py 25 30 minus inout` flagged seeds 48 and 54. `reduce.py` cut them to 16 to 19 lines. All three end with a change that nothing uses, and Swift 6.6-dev is honest about all three. The example is a smaller version written by hand.
