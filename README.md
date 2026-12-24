# Veridic

Finds debuggers that show wrong values.

When a compiler optimizes a program, it leaves notes so the debugger can still find each variable. If a note is wrong, the debugger shows a wrong value as if it were right. Veridic looks for that.

## What works today

One small Swift program is compiled with `-Onone` and `-O`. LLDB stops both at the line marked `// STOP`, and Veridic compares every variable.

- **same**: both builds show the same value
- **missing**: the debugger says it has no value, which is honest
- **WRONG**: the debugger shows a different value

The `-Onone` value is treated as the real one for now.

## Run it

Needs a Mac with Xcode or its command line tools.

```
xcrun python3 compare.py programs/first.swift
xcrun python3 -m unittest
```

## Earlier work

Debug² ([Who is Debugging the Debuggers?](https://arxiv.org/pdf/2011.13994)) compared optimized and unoptimized runs for C and Rust. Veridic applies that idea to Swift.
