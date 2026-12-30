@inline(never) func update(_ x: inout Int, _ y: Int) {
    x = x &+ y
}

@inline(never) func checkpoint() {
    print("checkpoint")
}

@inline(never) func work(_ a: Int, _ b: Int) -> Int {
    var u = a
    update(&u, b)
    let half = u / 2
    u = a ^ b
    checkpoint()
    return half
}

print("result", work(CommandLine.arguments.count, 99))
