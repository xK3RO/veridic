import random
import sys

HEADER = """@inline(never)
func checkpoint(_ value: Int) {
    print("checkpoint", value)
}

@inline(never)
func mix(_ x: Int, _ y: Int) -> Int {
    return (x &* 31) ^ (y &+ 7)
}

@inline(never)
func work(_ a: Int, _ b: Int) -> Int {
"""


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


def generate(seed):
    rng = random.Random(seed)
    ints = ["a", "b"]
    changeable = []
    body = []

    for i in range(rng.randint(5, 10)):
        kinds = ["let", "var", "bool", "double"]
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
    body.append(f"return {rng.choice(ints)} ^ {rng.choice(ints)}")

    # the argument count is only known when it runs, so the inputs can't be computed early
    call = f"work(CommandLine.arguments.count &+ {rng.randint(0, 50)}, {rng.randint(1, 50)})"
    lines = [f"    {line}" for line in body]
    return HEADER + "\n".join(lines) + f"\n}}\n\nprint(\"result\", {call})\n"


if __name__ == "__main__":
    print(generate(int(sys.argv[1])), end="")
