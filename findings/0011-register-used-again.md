# The debugger works out a value from a register that now holds something else

Status: probably the same bug as [llvm/llvm-project#49957](https://github.com/llvm/llvm-project/issues/49957), open since June 2021, so not reported again. That report starts from LLVM's machine code for 32-bit Arm. These examples start from Swift and C, and the cause is in the same step of the compiler. No LLVM developer has confirmed that they are the same. In Swift 6.4.4, and in the nightly builds of 6.5 and 6.6-dev from December 2026.

## Example

```swift
@inline(never) func work(_ a: Int, _ b: Int) -> Int {
    var w = b % 8
    if b == 0 {
        w = a
    }
    let x = a &- 5
    let y = x &- b
    checkpoint(b &* 2)
    return y &- (x &- w)
}
```

The full program is `findings/0011-register-used-again.swift`. From the repo's folder:

```
mkdir -p build
swiftc -g -O findings/0011-register-used-again.swift -o build/again
lldb -b -o 'b 0011-register-used-again.swift:12' -o run -o 'frame variable x y' build/again
```

`a` is 39 and `b` is 10, so `x` is 34 and `y` is 24 when the program stops. LLDB shows -3 and -13. The -3 is `w - 5`, and `x` never had that value.

| Compiler | Debugger | `-Onone` | `-O` | `-Osize` |
|---|---|---|---|---|
| Swift 6.4.4 | LLDB 21.0.0 | 34 | **-3** | not available |
| Swift 6.5-dev | LLDB 23.0.0 | 34 | **-3** | not available |
| Swift 6.6-dev | LLDB 23.0.0 | 34 | **-3** | not available |

All on Ubuntu 24.04, x86_64. Not tested on a Mac.

## Cause

The compiler removes `x` and `y`, since `y - (x - w)` is just `w - b`. It writes down that `x` is `a - 5`, which is right.

`a` is in register `r14`. The program doesn't need `a` after the `if`, so LLVM uses `r14` for `w` too:

```
movq  %rdi, %r14         # r14 is a
testq %rsi, %rsi
je    .LBB2_2
...
movq  %rbx, %r14
subq  %rax, %r14         # r14 is w, if b isn't 0
.LBB2_2:
#DEBUG_VALUE: x <- [DW_OP_constu 5, DW_OP_minus, DW_OP_stack_value] $r14
```

The record for `x` still says "`r14` minus 5", so it reads `w`. LLVM's `register-coalescer` pass does this. It joins two variables that can share a register. Before it the record points at the copy of `a`, and after it at the shared register.

This doesn't happen when LLVM follows variables by instruction instead of by register. With `-Xllvm -experimental-debug-variable-locations=true`, LLDB shows 34 and 24. [Finding 0010](0010-old-value-from-argument.md) needs the same setting, but happens in another step.

## Without Swift

`findings/0011-register-used-again.c` does the same in C. `x` should be 34:

```
clang -g -O2 findings/0011-register-used-again.c -o build/again
lldb -b -o 'b 9' -o run -o 'frame variable x' build/again
```

| Compiler, on x86_64 | `-O2` | `-O2`, following registers |
|---|---|---|
| clang 21.0.0, comes with Swift 6.4.4 | **15** | same as `-O2` |
| clang 23.0.0, comes with Swift 6.6-dev | **15** | same as `-O2` |
| clang 18, from Ubuntu | not available | **15** |
| clang 23.1.7, from conda-forge | not available | **15** |

"Following registers" is the option `-mllvm -experimental-debug-variable-locations=false`. Swift's clang already works that way here. The first two rows were read with LLDB and the last two with gdb.

For arm64, clang 18, 20 and 23.1.7 write the wrong place without any extra options, for Linux and for macOS. This only reads what `clang -S` writes. Nothing was run on arm64.

## How it was found

`sweep.py 0 30 minus branches` on 6.6-dev flagged seed 10 as "not an old value", and `reduce.py` cut it from 30 lines to 17. `compare.py` now builds such a program once more with the setting above, and says "register used again" if the wrong value is gone.
