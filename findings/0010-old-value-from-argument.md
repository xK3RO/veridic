# The debugger shows an old value that was worked out from an argument

Status: reported as [llvm/llvm-project#258164](https://github.com/llvm/llvm-project/issues/258164), not confirmed by LLVM developers yet. In the nightly builds of Swift 6.5 and 6.6-dev from December 2026, but not in Swift 6.4.4. The cause is in LLVM. A search of LLVM's and Swift's issues on December 31, 2026 found no matching report, but one could have been missed. The closest is [llvm/llvm-project#39933](https://github.com/llvm/llvm-project/issues/39933), about the same step of the compiler, which was fixed in 2019.

## Example

```swift
@inline(never) func work(_ a: Int, _ b: Int) -> Int {
    var v = a % 5
    v = a &+ b
    checkpoint(a)
    return 0
}
```

The full program is `findings/0010-old-value-from-argument.swift`. From the repo's folder:

```
mkdir -p build
swiftc -g -O findings/0010-old-value-from-argument.swift -o build/argument
lldb -b -o 'b 0010-old-value-from-argument.swift:8' -o run -o 'frame variable v' build/argument
```

`a` is 43 and `b` is 19, so `v` is 62 when the program stops. LLDB shows 3, which is `a % 5`, the value before the last change.

| Compiler | Debugger | `-Onone` | `-O` | `-Osize` |
|---|---|---|---|---|
| Swift 6.4.4 | LLDB 21.0.0 | 62 | not available | not available |
| Swift 6.5-dev | LLDB 23.0.0 | 62 | **3** | **3** |
| Swift 6.6-dev | LLDB 23.0.0 | 62 | **3** | **3** |

"Not available" is honest. A similar program in C is honest with clang 21.0.0 and 23.0.0 at `-O2`. All on Ubuntu 24.04, x86_64. Not tested on a Mac.

## Cause

Swift does its part right. Nothing uses `v`, and `b` is removed, so the compiler says that `v` is `a % 5` and then that it is unknown. In the output of `-emit-ir`:

```
#dbg_value(i64 %0, "v", !DIExpression(DW_OP_constu, 5, DW_OP_mod, DW_OP_stack_value))
#dbg_value(i64 undef, "v", !DIExpression())
call checkpoint
```

LLVM then turns this into machine code, and swaps the two. In the output of `-S`:

```
#DEBUG_VALUE: v <- undef
#DEBUG_VALUE: v <- [DW_OP_constu 5, DW_OP_mod, DW_OP_stack_value] $rdi
callq checkpoint
```

`a` arrives in a register. LLVM copies it to another one and back for the call, and after each copy it repeats the records that use `a`. That happens at the end of `SelectionDAGISel::runOnMachineFunction`. It doesn't check if the variable changed in between, so the repeated record ends up after the newer one.

This is skipped when LLVM follows variables by instruction instead of by register. It does that by default on x86_64, but Swift's version of LLVM doesn't here. With `-Xllvm -experimental-debug-variable-locations=true`, the example is honest.

## Without Swift

`findings/0010-old-value-from-argument.ll` has the same two records in 10 lines of LLVM's own language. For arm64, LLVM swaps them without any extra options:

```
llc -mtriple=aarch64-linux-gnu findings/0010-old-value-from-argument.ll -o -
```

| LLVM | x86_64 | x86_64, following registers | arm64 Linux | arm64 macOS |
|---|---|---|---|---|
| 19, from Ubuntu | right | **swapped** | **swapped** | **swapped** |
| 20, from Ubuntu | right | **swapped** | **swapped** | **swapped** |
| 23.1.7, from conda-forge | right | **swapped** | **swapped** | **swapped** |

"Following registers" is the option `-experimental-debug-variable-locations=false`. This only reads what `llc` writes. Nothing was run on arm64.

## How it was found

`sweep.py 50 100` on 6.6-dev flagged seed 142, and `reduce.py` cut it from 25 lines to 12. The example is a smaller version written by hand. Seeds 28 and 51 have the same cause, since the option above makes them honest too. Seeds 12, 89, 101 and 102 stay wrong with it, so old values after an `if` are something else, see [finding 0001](0001-stale-value-after-if.md).
