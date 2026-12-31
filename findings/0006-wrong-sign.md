# The debugger shows a subtraction with the wrong sign

Status: reported as [llvm/llvm-project#257736](https://github.com/llvm/llvm-project/issues/257736), not confirmed by LLVM developers yet. A search of LLVM's issues on December 27, 2026 found the same mistake for multiplied decimals, [llvm/llvm-project#220208](https://github.com/llvm/llvm-project/issues/220208), which is open. It found no report for whole numbers and subtraction, but one could have been missed.

## Example

This one is in C, so it isn't a Swift bug:

```c
__attribute__((noinline)) long work(long a, long b) {
  long x = a - 8;
  checkpoint(b);
  return b - x;
}
```

The full program is `findings/0006-wrong-sign.c`. From the repo's folder:

```
mkdir -p build
clang -O2 -g findings/0006-wrong-sign.c -o build/sign
lldb -b -o 'b 0006-wrong-sign.c:5' -o run -o 'frame variable' build/sign
```

`a` is 11, so `x` is 3. The debugger shows `x = -3`, which is `8 - a`. It also happens with `-O1`. The program itself returns the right number.

| Compiler | Debugger | System | Shows `x` as |
|---|---|---|---|
| clang 18, from Ubuntu | read from the output of `clang -S -emit-llvm` | Ubuntu 24.04, x86_64 | `8 - a` |
| clang 21.0.0, from Swift 6.4.4 | LLDB 21.0.0 | Ubuntu 24.04, x86_64 | -3 |
| clang 23.0.0, from Swift 6.6-dev | LLDB 23.0.0 | Ubuntu 24.04, x86_64 | -3 |
| clang 23.1.7, from conda-forge | GDB | Ubuntu 24.04, x86_64 | -3 |

Swift 6.4.4 and 6.6-dev do the same for `let x = a &- 8` followed by `return b &- x`. Not tested on a Mac.

## Cause

LLVM's `reassociate` pass turns `b - x` into `b + (-x)`. To get `-x`, it works out `8 - a` in place of `a - 8`. The debug info for `x` still points there, so it now means `-x`.

To see that it's this pass, with clang and opt 23.1.7:

```
clang -g -O0 -Xclang -disable-O0-optnone -S -emit-llvm findings/0006-wrong-sign.c -o build/0.ll
opt -passes=mem2reg -S build/0.ll -o build/before.ll
opt -passes=reassociate -S build/before.ll -o build/after.ll
```

In `before.ll` the debug record for `x` points at `a - 8`. In `after.ll` it points at `0 - a + 8`, and the only thing in between is `reassociate`:

```
  %3 = sub nsw i64 %0, 8
    #dbg_value(i64 %3, ...)          # before

    #dbg_value(i64 %.neg1, ...)      # after
  %.neg = sub i64 0, %0
  %.neg1 = add i64 %.neg, 8
```

## How it was found

`sweep.py 28 1 tuples` flagged a tuple whose two parts trade places, and that program had an old value left over, like [finding 0002](0002-stale-value-after-unused-loop.md). A version written by hand to look into it, with `return pair.0 &- pair.1` at the end, showed -3 for a part that was 3. That was a different bug, and it needs neither tuples nor Swift.

Since then, `sweep.py 25 35 minus` flags numbers with the wrong sign in seeds 30 and 50. Those two were not traced through the compiler.
