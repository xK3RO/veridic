import re

PIECE = re.compile(r"(.*?)DW_OP_piece (0x[0-9a-f]+)(?:, )?")
COMPARISON = re.compile(r"DW_OP_(lt|le|gt|ge)\b")
# the last two forms are how LLDB prints a number that is always the same
CONSTANT = re.compile(
    r"DW_OP_(lit\d+|const\w+ [-+]?\w+), DW_OP_stack_value"
    r"|DW_OP_implicit_value( 0x[0-9a-f]+)+"
    r"|<decoding error>( [0-9a-f]{2})+"
)
VARIABLE = re.compile(r'Variable: .*?name = "([^"]*)".*location = (.*), decl = ')


def find_locations(lookup):
    # variable name to location, from the text of LLDB's "image lookup -v"
    locations = {}
    for name, location in VARIABLE.findall(lookup):
        locations.setdefault(name, location)
    return locations


def described_bytes(location):
    # the byte ranges a location covers, or None if it covers the whole variable
    pieces = PIECE.findall(location.split("-> ")[-1])
    if not pieces:
        return None
    ranges = []
    start = 0
    for where, size in pieces:
        end = start + int(size, 16)
        # a piece with nothing in front of it means "these bytes are unknown"
        if where:
            ranges.append((start, end))
        start = end
    return ranges


def known_problem(location, start, size):
    # something about the debug info that can explain a wrong value, or None
    if not is_described(location, start, size):
        return "undescribed"
    if COMPARISON.search(location.split("-> ")[-1]):
        return "comparison"
    return "constant" if is_constant(location) else None


def is_constant(location):
    # True if the debug info has a fixed number, instead of a place to read the value from
    return bool(CONSTANT.fullmatch(location.split("-> ")[-1]))


def is_described(location, start, size):
    ranges = described_bytes(location)
    if ranges is None:
        return True
    known = {byte for first, last in ranges for byte in range(first, last)}
    return all(byte in known for byte in range(start, start + size))
