# LLDB shows a variable's value from before a loop

Status: not reported yet, not confirmed by Swift developers.

## Example

```swift
struct Point {
    var x: Int
    var y: Int
}
@inline(never) func checkpoint(_ value: Int) {
    print("checkpoint", value)
}
@inline(never) func mix(_ x: Int, _ y: Int) -> Int {
    return (x &* 31) ^ (y &+ 7)
}
@inline(never) func work(_ a: Int, _ b: Int) -> Int {
    var p0 = Point(x: a ^ a, y: mix(a, b))
    var p1 = Point(x: p0.y &- 15, y: a &+ a)
    p1.x = a % 1
    var v5 = p1.y &+ p1.x
    for i in 1...6 {
        p1.x = p1.x &+ (p0.y &- 5) &* i
    }
    checkpoint(p0.y)  // STOP
    return b ^ v5
}
print("result", work(CommandLine.arguments.count &+ 41, 9))
```

This is saved as `findings/0002-stale-value-after-unused-loop.swift`. From the repo's folder:

```
mkdir -p build
swiftc -g -O findings/0002-stale-value-after-unused-loop.swift -o build/loop
lldb -b -o 'b 0002-stale-value-after-unused-loop.swift:19' -o run -o 'frame variable p1' build/loop
```

`p1.x` is really 26901. LLDB shows 0, its value before the loop. With `-Onone` LLDB shows 26901.

`p1.y` also shows 0 with `-O`, but that's a different problem. The debug info leaves `p1.y` out, and LLDB fills in 0 ([llvm/llvm-project#42471](https://github.com/llvm/llvm-project/issues/42471)).

Tested with Apple Swift 6.4 (swiftlang-6.4.0.34.1) and lldb-2103.0.34.103 on macOS, Apple Silicon.

## Likely cause

LLDB reads the place that the debug info names. The debug info is what's wrong.

The loop changes `p1.x`, but the program never uses the result, so the compiler removes the loop. In the output of `-emit-irgen`, which is what Swift hands to LLVM, the loop is already gone. The only record left for `p1.x` is its value from before the loop, so the old value looks valid after it.

This is different from [finding 0001](0001-stale-value-after-if.md), where Swift still records the new value and LLVM loses it.

## How it was found

`sweep.py 37 1 structs` flagged `p1.x`, and `reduce.py` cut the program from 35 lines to 22.

## Also seen with

Tuples whose parts trade places, on Swift 6.4.4 for Linux:

```swift
var q3 = (a &* 14, q1.0 % 2)
q3 = (q3.1, q3.0)
checkpoint(q3.0)  // STOP
```

`q3.1` is really `a &* 14`, but nothing uses it, so the compiler removes the multiplication. LLDB shows the value from before the swap. In the output of `-emit-sil` the old record is still there and nothing says that it ended. Swift 6.6-dev leaves `q3.1` out of the debug info instead, and LLDB fills in 0. `sweep.py 39 1 tuples` found it. It wasn't tested on a Mac.
