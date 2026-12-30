import random
import sys

HEADER = """@inline(never) func checkpoint(_ value: Int) {
    print("checkpoint", value)
}

@inline(never) func mix(_ x: Int, _ y: Int) -> Int {
    return (x &* 31) ^ (y &+ 7)
}

@inline(never) func work(_ a: Int, _ b: Int) -> Int {
"""


# extra kinds of statement, off by default so that old seeds keep giving the same program
EXTRAS = {
    "structs": "struct Point {\n    var x: Int\n    var y: Int\n}\n\n",
    "optionals": "",
    "enums": "enum Color {\n    case red, green, blue\n}\n\n",
    "sizes": "",
    "floats": "",
    "tuples": "",
    "minus": "",
    "branches": "",
    "inout": "@inline(never) func update(_ x: inout Int, _ y: Int) {\n    x = x &+ (y &* 3)\n}\n\n",
}

SIZES = ["Int8", "UInt8", "Int16", "UInt16", "Int32", "UInt32"]


def int_expression(rng, ints):
    x, y = rng.choice(ints), rng.choice(ints)
    n = rng.randint(1, 20)
    # the & operators wrap around, so a big number can't crash the program
    return rng.choice([
        f"{x} &+ {y}",
        f"{x} &- {n}",
        f"{x} &* {n}",
        f"{x} ^ {y}",
        f"{x} / {n}",
        f"{x} % {n}",
        f"mix({x}, {y})",
    ])


def bool_expression(rng, ints):
    x, y = rng.choice(ints), rng.choice(ints)
    return f"{x} {rng.choice(['<', '>', '==', '!='])} {y}"


def color(rng):
    return "Color." + rng.choice(["red", "green", "blue"])


def branches(rng, name, value, ints):
    """A variable that gets its value from an if and else, or from a switch."""
    first, second = int_expression(rng, ints), int_expression(rng, ints)
    if rng.random() < 0.5:
        return [
            f"var {name} = {value}",
            f"if {bool_expression(rng, ints)} {{",
            f"    {name} = {first}",
            "} else {",
            f"    {name} = {name} &+ ({second})",
            "}",
        ]
    return [
        f"var {name} = {value}",
        f"switch {rng.choice(ints)} % 3 {{",
        f"case 0: {name} = {first}",
        f"case 1: {name} = {name} &* 3",
        f"default: {name} = {second}",
        "}",
    ]


def generate(seed, extras=()):
    rng = random.Random(seed)
    ints = ["a", "b"]
    changeable = []
    body = []

    for i in range(rng.randint(5, 10)):
        kinds = ["let", "var", "bool", "double"]
        kinds += list(extras) * 2
        if changeable:
            kinds += ["change", "if", "loop"] * 2
        kind = rng.choice(kinds)
        value = int_expression(rng, ints)

        if kind == "let":
            body.append(f"let n{i} = {value}")
            ints.append(f"n{i}")
        elif kind == "var":
            body.append(f"var v{i} = {value}")
            ints.append(f"v{i}")
            changeable.append(f"v{i}")
        elif kind == "bool":
            body.append(f"let t{i} = {bool_expression(rng, ints)}")
        elif kind == "double":
            body.append(f"let d{i} = Double({rng.choice(ints)}) / {rng.randint(2, 9)}")
        elif kind == "structs":
            body.append(f"var p{i} = Point(x: {value}, y: {int_expression(rng, ints)})")
            ints += [f"p{i}.x", f"p{i}.y"]
            changeable += [f"p{i}.x", f"p{i}.y"]
        elif kind == "optionals":
            test = bool_expression(rng, ints)
            if rng.random() < 0.5:
                body.append(f"let o{i}: Int? = {test} ? nil : {value}")
                ints.append(f"(o{i} ?? {rng.randint(1, 9)})")
            else:
                body.append(f"let o{i}: Double? = {test} ? nil : Double({rng.choice(ints)}) / 3")
        elif kind == "enums":
            body.append(f"var c{i} = {bool_expression(rng, ints)} ? {color(rng)} : {color(rng)}")
            body.append(f"if {bool_expression(rng, ints)} {{")
            body.append(f"    c{i} = {color(rng)}")
            body.append("}")
            ints.append(f"(c{i} == {color(rng)} ? {rng.randint(1, 9)} : {rng.choice(ints)})")
        elif kind == "sizes":
            # keeps only the low bits, so a big number can't crash the program
            body.append(f"var s{i} = {rng.choice(SIZES)}(truncatingIfNeeded: {value})")
            if rng.random() < 0.5:
                body.append(f"if {bool_expression(rng, ints)} {{")
                body.append(f"    s{i} = s{i} &+ {rng.randint(1, 99)}")
                body.append("}")
            ints.append(f"Int(s{i})")
        elif kind == "floats":
            body.append(f"var f{i} = Float({rng.choice(ints)}) / {rng.randint(2, 9)}")
            if rng.random() < 0.5:
                body.append(f"if {bool_expression(rng, ints)} {{")
                body.append(f"    f{i} = f{i} * {rng.randint(2, 9)}")
                body.append("}")
            # a comparison, because turning a huge Float into an Int crashes
            ints.append(f"(f{i} > {rng.randint(1, 9)} ? {rng.randint(1, 9)} : {rng.choice(ints)})")
        elif kind == "tuples":
            body.append(f"var q{i} = ({value}, {int_expression(rng, ints)})")
            if rng.random() < 0.5:
                # both parts trade places in one step
                body.append(f"q{i} = (q{i}.1, q{i}.0)")
            ints += [f"q{i}.0", f"q{i}.1"]
            changeable += [f"q{i}.0", f"q{i}.1"]
        elif kind == "minus":
            body.append(f"let m{i} = {rng.choice(ints)} &- {rng.choice(ints)}")
            ints.append(f"m{i}")
        elif kind == "branches":
            body += branches(rng, f"w{i}", value, ints)
            ints.append(f"w{i}")
            changeable.append(f"w{i}")
        elif kind == "inout":
            # update gets the variable's address, so it has to be in memory for a moment
            body.append(f"var u{i} = {value}")
            body.append(f"update(&u{i}, {rng.choice(ints)})")
            ints.append(f"u{i}")
            changeable.append(f"u{i}")
        elif kind == "change":
            body.append(f"{rng.choice(changeable)} = {value}")
        elif kind == "if":
            body.append(f"if {bool_expression(rng, ints)} {{")
            body.append(f"    {rng.choice(changeable)} = {value}")
            body.append("}")
        elif kind == "loop":
            target = rng.choice(changeable)
            body.append(f"for i in 1...{rng.randint(2, 6)} {{")
            body.append(f"    {target} = {target} &+ ({value}) &* i")
            body.append("}")

    body.append(f"checkpoint({rng.choice(ints)})  // STOP")
    # with minus, the compiler may turn the last numbers around to save a step
    sign = "&-" if "minus" in extras else "^"
    body.append(f"return {rng.choice(ints)} {sign} {rng.choice(ints)}")

    # the argument count is only known when it runs, so the inputs can't be computed early
    call = f"work(CommandLine.arguments.count &+ {rng.randint(0, 50)}, {rng.randint(1, 50)})"
    lines = [f"    {line}" for line in body]
    types = "".join(EXTRAS[extra] for extra in extras)
    return types + HEADER + "\n".join(lines) + f"\n}}\n\nprint(\"result\", {call})\n"


if __name__ == "__main__":
    print(generate(int(sys.argv[1]), sys.argv[2:]), end="")
