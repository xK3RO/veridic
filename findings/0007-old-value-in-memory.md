# The debugger shows a value from memory that is out of date

Status: probably part of a known LLVM problem, [llvm/llvm-project#48063](https://github.com/llvm/llvm-project/issues/48063), which has been open since 2021. That report is about C variables whose address is given to a function, and it says that the value after an `if` gets lost. Its example loses the value before the call and this one after it, and LLVM developers haven't confirmed that they are the same. A search on December 28, 2026 found no report for Swift, but one could have been missed.

## Example

```swift
@inline(never) func work(_ a: Int, _ b: Int) -> Int {
    var u = a
    update(&u, b)
    if a < b {
        u = a &* 7
    }
    checkpoint()
    return u
}
```

The full programs are `findings/0007-old-value-in-memory.swift` and, in C, `findings/0007-old-value-in-memory.c`. From the repo's folder:

```
mkdir -p build
swiftc -g -O findings/0007-old-value-in-memory.swift -o build/memory
lldb -b -o 'b 0007-old-value-in-memory.swift:15' -o run -o 'frame variable u' build/memory
```

`a` is 1 and `b` is 99, so `u` is 7 when the program stops, and it returns 7. LLDB shows 100, the value that `update` left behind.

| Compiler | Debugger | Shows 7 | Shows 100 |
|---|---|---|---|
| Swift 6.4.4 | LLDB 21.0.0 | `-Onone` | `-O`, `-Osize` |
| Swift 6.6-dev | LLDB 23.0.0 | `-Onone` | `-O`, `-Osize` |
| clang 21.0.0, from Swift 6.4.4 | LLDB 21.0.0 | `-O0`, `-O1` | `-O2`, `-O3` |
| clang 23.1.7, from conda-forge | LLDB 21.0.0 | `-O0`, `-O1` | `-O2`, `-O3` |

All on Ubuntu 24.04, x86_64. Not tested on a Mac.

## Cause

`update` needs the address of `u`, so `u` lives in memory. Swift gives LLVM one debug record for it, at the top of the function, that says "the value is whatever is at this address":

```
  #dbg_value(ptr %3, ..., !DIExpression(DW_OP_deref))
```

LLVM then finds that it can return the new value straight from a register, so nobody reads it from memory again. Its `DSEPass`, which removes writes that nobody reads, deletes this line:

```
  store i64 %8, ptr %3
```

The debug record stays as it was, so the debugger still reads the memory, where the old value is. To see it, add `-Xllvm -print-changed` and compare the output before and after `DSEPass`.

Clang writes a record for every change, called [assignment tracking](https://llvm.org/docs/AssignmentTracking.html). In C, `DSEPass` deletes the write but keeps the record for `u = a * 7`. A later pass, `SimplifyCFGPass`, turns the `if` into a single `select` instruction, and the record is gone after that. So the debugger ends up with the same old value. Turning assignment tracking off gives 100 too.

## How it was found

`sweep.py 0 30 inout` flagged three programs with this shape, seeds 0, 11 and 20. The example is a smaller version written by hand. The three programs themselves were not traced through the compiler.
