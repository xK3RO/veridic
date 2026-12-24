struct Point {
    var x: Int
    var y: Int
}

@inline(never) func checkpoint(_ value: Int) {
    print("checkpoint", value)
}

@inline(never) func work(_ a: Int, _ b: Int) -> Int {
    var p = Point(x: a &* 3, y: b)
    p.x = p.x &+ b
    if p.y > a {
        p.y = b / 3
    }
    checkpoint(p.x)  // STOP
    return p.y ^ b
}

print("result", work(CommandLine.arguments.count &+ 3, 42))
