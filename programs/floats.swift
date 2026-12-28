@inline(never) func checkpoint(_ value: Int) {
    print("checkpoint", value)
}

@inline(never) func work(_ a: Int, _ b: Int) -> Int {
    let tenth = Float(a) / 10
    let big = Float(a) * 1e30
    let small = Float(a) / 3e38
    let whole = Float(b)
    let sixteen = Float(16777216 &+ a)
    let maybe: Float? = a > b ? nil : Float(a) / 7
    let none: Float? = a > b ? Float(a) / 7 : nil
    let nan = Float(a &- 1) / Float(a &- 1)
    let infinite = Float(a) / Float(a &- 1)
    let minus = -Float(a) / 1e7
    let (x, y) = (a / 2, b / 2)
    let pair = (x, Float(y) / 3)
    checkpoint(a)  // STOP
    return a ^ b
}

print("result", work(CommandLine.arguments.count, 20))
