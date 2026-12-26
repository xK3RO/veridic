# LLDB shows a struct field's value from before a function call set it

Status: not reported yet, not confirmed by Swift developers. A web search on December 24, 2026 found no matching report, but Swift's issue list wasn't searched.

## Example

```swift
@inline(never) func mix(_ x: Int, _ y: Int) -> Int {
    return (x &* 31) ^ (y &+ 7)
}
@inline(never) func work(_ a: Int, _ b: Int) -> Int {
    var p1 = Point(x: a &* 7, y: a &+ b)
    p1.y = b / 20
    p1.x = p1.x &+ p1.y
    let n5 = p1.x &+ p1.x
    p1.y = mix(b, n5)
    checkpoint(p1.x)  // STOP
    return n5 ^ n5
}
```

The full program is `findings/0003-stale-field-after-call.swift`. From the repo's folder:

```
mkdir -p build
swiftc -g -O findings/0003-stale-field-after-call.swift -o build/field
lldb -b -o 'b 0003-stale-field-after-call.swift:17' -o run -o 'frame variable p1' build/field
```

`p1.y` is really 478. LLDB shows 0, its value from `b / 20`. With `-Onone` LLDB shows 478.

| Swift | System | LLDB shows |
|---|---|---|
| 6.4.4 | Ubuntu 24.04, x86_64 | 0 |
| 6.6-dev (e1de4d705f1c0d5) | Ubuntu 24.04, x86_64 | 0 |

Not tested on a Mac yet.

## Likely cause

LLDB reads the place that the debug info names. The debug info is what's wrong.

In the output of `-emit-irgen` with Swift 6.4.4, the call to `mix` is still there, but no debug record says that its result is now `p1.y`. The last record for `p1.y` is the one for `b / 20`, so the old value looks valid after the call.

In [finding 0002](0002-stale-value-after-unused-loop.md) the code that changes the value is removed. Here it still runs. Using a plain `Int` instead of the struct field loses the record too, but LLDB then says the value is optimized out, which is honest.

## How it was found

`sweep.py 63 1 structs` flagged `p1.y`, and `reduce.py` cut the program from 29 lines to 20.

## Also seen with

`sweep.py 33 1 structs optionals enums`, on Swift 6.4.4 for Linux. `p1.x` is set by `mix` in the same way, and LLDB shows its value from before the call. The compiler output for this one was not checked.
