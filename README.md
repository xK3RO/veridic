# Veridic

Finds debuggers that show wrong values.

When a compiler optimizes a program, it leaves notes so the debugger can still find each variable. If a note is wrong, the debugger shows a wrong value as if it were right. Veridic looks for that.

## What works today

Veridic builds one small Swift program with `-Onone` and `-O`. It also makes a copy that prints its own variables, because printing a value can change how the compiler optimizes it. The printed values are the real ones.

LLDB stops each of the four builds at the line marked `// STOP`, and Veridic checks every variable:

- **same**: LLDB shows the real value
- **missing**: LLDB says it has no value, which is honest
- **WRONG**: LLDB shows a different value

It handles `Int`, `Bool` and `Double` variables so far.

## Run it

Needs a Mac with Xcode or its command line tools.

```
xcrun python3 compare.py programs/first.swift
xcrun python3 -m unittest
```

## Earlier work

Debug² ([Who is Debugging the Debuggers?](https://arxiv.org/pdf/2011.13994)) compared optimized and unoptimized runs for C and Rust. Veridic applies that idea to Swift.
