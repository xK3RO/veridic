# LLDB shows the old value of a variable changed inside an `if`

Status: reported as [swiftlang/swift#95829](https://github.com/swiftlang/swift/issues/95829), not confirmed by Swift developers yet. A similar LLVM bug is open: [llvm/llvm-project#210660](https://github.com/llvm/llvm-project/issues/210660).

## Example

```swift
@inline(never) func checkpoint(_ value: Int) {
}
@inline(never) func work(_ a: Int, _ b: Int) -> Int {
    let n4 = a &- 17
    var v5 = n4 % 4
    if v5 != n4 {
        v5 = b ^ v5
    }
    checkpoint(v5)  // STOP
    return n4 ^ v5
}
print("result", work(CommandLine.arguments.count &+ 1, 42))
```

Save it as `s12.swift`, then:

```
swiftc -g -O s12.swift -o s12
lldb -b -o 'b s12.swift:9' -o run -o 'frame variable' s12
```

`v5` is really -41. LLDB shows -3, its value before the `if`. With `-Onone` LLDB shows -41.

Tested with Apple Swift 6.4 (swiftlang-6.4.0.34.1) and lldb-2103.0.34.103 on macOS, Apple Silicon. Swift 6.4.4 on Ubuntu 24.04, x86_64, shows the same wrong value.

## Likely cause

LLDB reads the place that the debug info names. The debug info is what's wrong.

The output of `-emit-irgen` and `-emit-ir` shows two steps:

1. Swift's own output records the variable's value before the `if` and inside it. It records nothing where the two paths join.
2. After LLVM optimizes, the `if` is a `select`. The record from inside the `if` is gone, and only the old one is left.

So the old value looks valid after the `if`. Whether Swift should add a record at the join, or LLVM should drop the old one, is a question for their developers.

## How it was found

`sweep.py` flagged seed 12, and `reduce.py` cut it from 26 lines to 12.

## Also seen with

Enums. In `sweep.py 37 1 enums`, `c5` is changed from `green` to `red` inside an `if`, and LLDB still shows `green`. The debug info has the same gap where the paths join.

## A value the variable never had

```swift
var v4 = (f3 > 4 ? 1 : (f2 > 5 ? 5 : b)) &- 19
if (f3 > 4 ? 1 : (f2 > 5 ? 5 : b)) > v4 {
    v4 = b &+ b
}
```

The full program is `findings/0001-value-from-skipped-branch.swift`. `f3` is 12, so `v4` starts at -18 and the `if` makes it 48. On Swift 6.4.4 for Linux, LLDB shows 5. That is `b - 19`, the start value for a choice the program didn't take.

The gap is the same: Swift's own output has a record in each branch and none where they join. LLVM then merges the branches into one block, and the record that stays is the one from the skipped branch. Swift 6.6-dev on Linux says there is no value, which is honest. It wasn't tested on a Mac.

`sweep.py 54 1 floats` found it. The label is "not an old value", because `v4` was never 5.
