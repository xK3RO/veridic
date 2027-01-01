@inline(never) func checkpoint(_ value: Int) {
    print("checkpoint", value)
}

@inline(never) func work(_ a: Int, _ b: Int) -> Int {
    var v = a % 5
    v = a &+ b
    checkpoint(a)  // STOP
    return 0
}

print("result", work(CommandLine.arguments.count &+ 42, 19))
