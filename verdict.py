def verdict(real, shown):
    # None means the debugger admitted it has no value
    if shown is None:
        return "missing"
    if shown == real:
        return "same"
    return "WRONG"
