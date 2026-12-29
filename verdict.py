import struct


def unwrap(text):
    # Swift prints Optional(5) where LLDB shows 5
    if text.startswith("Optional(") and text.endswith(")"):
        return text[len("Optional("):-1]
    return text


def is_whole_number(text):
    try:
        int(text)
        return True
    except ValueError:
        return False


def as_float32(number):
    return struct.unpack("f", struct.pack("f", number))[0]


def shortest_float(shown):
    # LLDB writes the Float 0.1 as 0.100000001, and Swift prints the shortest text that means it
    if shown == "nil":
        return shown
    exact = as_float32(float(shown))
    texts = (f"{exact:.{digits}g}" for digits in range(1, 10))
    return next((text for text in texts if as_float32(float(text)) == exact), shown)


def same_value(real, shown):
    real = unwrap(real)
    if real == shown:
        return True
    # whole numbers must match exactly
    if is_whole_number(real):
        return False
    # Swift prints 30.0 where LLDB shows 30, so compare decimals as numbers
    try:
        a, b = float(real), float(shown)
    except ValueError:
        return False
    both_nan = a != a and b != b
    return a == b or both_nan


def wrong_sign(real, shown):
    """True if the debugger shows -5 for 5, or the other way around."""
    real = unwrap(real)
    return is_whole_number(real) and is_whole_number(shown) and int(real) == -int(shown) != 0


def verdict(real, shown, known=None):
    # None means the debugger admitted it has no value
    if shown is None:
        return "missing"
    # LLDB shows 0 for bytes the debug info leaves out: llvm/llvm-project issue 42471
    if known == "undescribed":
        return "undescribed"
    if same_value(real, shown):
        return "same"
    # LLDB compares negative numbers as if they were huge: llvm/llvm-project issue 202878
    if known == "comparison":
        return "comparison"
    return "WRONG"
