# The debugger shows one variable's bits as another variable

Status: this looks like [LLVM bug 50072](https://lists.llvm.org/pipermail/llvm-bugs/2021-April/091680.html), "Incorrect debug information with stack slot sharing", reported by someone else in April 2021 for 32-bit ARM. Its current state wasn't checked. Don't report it again.

## Example

This one is in C, so it isn't a Swift bug:

```c
__attribute__((noinline)) double work(long a) {
  long s = a * 3;
  asm volatile("" ::: "rbx", "rbp", "r12", "r13", "r14", "r15");
  checkpoint(a);
  double d = s / 4.0;
  checkpoint(a);
  return d + 1;
}
```

The `asm` line only makes the compiler run out of registers, so it has to keep `s` on the stack. It works on x86_64 only. The full program is `findings/0005-shared-stack-slot.c`. From the repo's folder:

```
mkdir -p build
clang -O2 -g findings/0005-shared-stack-slot.c -o build/slot
lldb -b -o 'b 0005-shared-stack-slot.c:9' -o run -o 'frame variable' build/slot
```

`a` is 12, so `s` is 36 and `d` is 9. The debugger shows `s = 4621256167635550208`. Those are the 64 bits of the Double 9.0, read as a whole number.

| Compiler | System | LLDB shows `s` as |
|---|---|---|
| clang 21.0.0, from Swift 6.4.4 | Ubuntu 24.04, x86_64 | 4621256167635550208 |
| clang 23.0.0, from Swift 6.6-dev | Ubuntu 24.04, x86_64 | 4621256167635550208 |

GDB shows the same number for the clang 21 program, so the debugger isn't the problem.

Not tested on a Mac.

## Cause

`s` isn't needed after `d` is worked out, so the compiler saves `d` in the same place on the stack. The debug info never says that `s` ended there. From the output of `clang -S`, shortened:

```
movq    %rax, (%rsp)        # s is saved at rsp+0
#DEBUG_VALUE: work:s <- [$rsp+0]
...
movsd   %xmm0, (%rsp)       # d is saved over it
#DEBUG_VALUE: work:d <- [$rsp+0]
```

With the option `-mllvm -no-stack-slot-sharing`, every saved value gets its own place, and `s` is 36 again.

## In Swift

Veridic's programs run into this in the copy that prints its variables, because the prints use up the registers. Two that were checked in the machine code, on Swift 6.4.4 for Linux:

- `sweep.py 43 1 sizes`: `s2` is 36 and LLDB shows 0, the lowest byte of the Double 9.0
- `sweep.py 66 1 enums`: `c2` is `blue` and LLDB shows `green`, from the lowest byte of the Double 0.666…

`compare.py` and `sweep.py` now build a program again with that option when a wrong value isn't an old one, and add the label "shared stack slot" if the wrong value goes away. It does for all seven seeds tried on Linux: 15, 37, 76, 94 and 98, and the two above.
