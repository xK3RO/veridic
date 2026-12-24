def block_end(lines, start):
    # the line that closes the { opened on this line, or the line itself
    depth = 0
    for i in range(start, len(lines)):
        depth += lines[i].count("{") - lines[i].count("}")
        if depth <= 0:
            return i
    return start


def smaller_versions(lines):
    for start in range(len(lines)):
        end = block_end(lines, start)
        # drop the line, or the whole block it opens
        yield lines[:start] + lines[end + 1:]
        if end > start:
            # keep what is inside the block, but drop its first and last line
            yield lines[:start] + lines[start + 1:end] + lines[end + 1:]


def shrink(lines, still_fails):
    # keep taking any smaller version that still fails, until none does
    while True:
        for smaller in smaller_versions(lines):
            if still_fails(smaller):
                lines = smaller
                break
        else:
            return lines
