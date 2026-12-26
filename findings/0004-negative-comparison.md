# LLDB says -4 is not less than 37

Status: already reported by someone else as [llvm/llvm-project#202878](https://github.com/llvm/llvm-project/issues/202878), "Wrong signedness when evaluating DW_OP_lt/le/gt/ge for generic types". Only its title was read, in the llvm-bugs mail of June 2026. Don't report it again.

## Example

This one is in C, so it isn't a Swift bug:

```c
__attribute__((noinline)) long work(long a, long b) {
  int less = a < b;
  int more = a > b;
  checkpoint(a);
  return a ^ b;
}
```

The full program is `findings/0004-negative-comparison.c`. From the repo's folder:

```
mkdir -p build
clang -O2 -g findings/0004-negative-comparison.c -o build/negative
lldb -b -o 'b 0004-negative-comparison.c:6' -o run -o 'frame variable' build/negative
```

`a` is -4 and `b` is 37, so `less` is 1 and `more` is 0. GDB shows that. LLDB shows `less = 0` and `more = 1`.

| LLDB | System | Result |
|---|---|---|
| 21.0.0, from Swift 6.4.4 | Ubuntu 24.04, x86_64 | wrong |
| 23.0.0, from Swift 6.6-dev (e1de4d705f1c0d5) | Ubuntu 24.04, x86_64 | wrong |

Not tested on a Mac yet.

## Cause

The debug info is right this time. The compiler removed the comparison, so the debug info tells the debugger to do it: take `a`, take `b`, then `DW_OP_lt`, which means "less than". LLDB compares the two as numbers without a sign, so -4 counts as a huge number.

## How it was found

`sweep.py 22 1 structs optionals enums` showed `c5` as `red` when it was `green`. The color was picked with `b > v1`, and `v1` was -4. `history.py` said that `red` was never an old value, which made it different from the other findings.

Until it's fixed, a wrong value that comes from a comparison like this is counted as **comparison** and not as WRONG. A different bug in the same value would be hidden too.
