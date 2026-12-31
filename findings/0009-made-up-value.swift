@inline(never) func checkpoint(_ value: Int) {
    print("checkpoint", value)
}

@inline(never) func work(_ a: Int, _ b: Int) -> Int {
    let half = Double(a) / 2
    let rest = a % 5
    checkpoint(b)
    return b &+ 1
}

print("result", work(CommandLine.arguments.count &+ 26, 38))
