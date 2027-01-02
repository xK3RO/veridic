@inline(never) func checkpoint(_ value: Int) {
    print("checkpoint", value)
}

@inline(never) func work(_ a: Int, _ b: Int) -> Int {
    var w = b % 8
    if b == 0 {
        w = a
    }
    let x = a &- 5
    let y = x &- b
    checkpoint(b &* 2)  // STOP
    return y &- (x &- w)
}

print("result", work(CommandLine.arguments.count &+ 38, 10))
