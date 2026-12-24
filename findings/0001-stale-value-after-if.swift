@inline(never) func checkpoint(_ value: Int) {
}
@inline(never) func work(_ a: Int, _ b: Int) -> Int {
    let n4 = a &- 17
    var v5 = n4 % 4
    if v5 != n4 {
        v5 = b ^ v5
    }
    checkpoint(v5)  // STOP
    return n4 ^ v5
}
print("result", work(CommandLine.arguments.count &+ 1, 42))
