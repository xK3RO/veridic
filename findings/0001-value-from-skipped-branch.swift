@inline(never) func checkpoint(_ value: Int) {
    print("checkpoint", value)
}
@inline(never) func work(_ a: Int, _ b: Int) -> Int {
    var f2 = Float(a) / 3
    var f3 = Float(b) / 2
    var v4 = (f3 > 4 ? 1 : (f2 > 5 ? 5 : b)) &- 19
    if (f3 > 4 ? 1 : (f2 > 5 ? 5 : b)) > v4 {
        v4 = b &+ b
    }
    print(v4)
    checkpoint((f3 > 4 ? 1 : (f2 > 5 ? 5 : b)))  // STOP
    return (f3 > 4 ? 1 : (f2 > 5 ? 5 : b)) ^ (f3 > 4 ? 1 : (f2 > 5 ? 5 : b))
}
print("result", work(CommandLine.arguments.count &+ 24, 24))
