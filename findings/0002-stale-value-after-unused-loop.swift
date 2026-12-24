struct Point {
    var x: Int
    var y: Int
}
@inline(never) func checkpoint(_ value: Int) {
    print("checkpoint", value)
}
@inline(never) func mix(_ x: Int, _ y: Int) -> Int {
    return (x &* 31) ^ (y &+ 7)
}
@inline(never) func work(_ a: Int, _ b: Int) -> Int {
    var p0 = Point(x: a ^ a, y: mix(a, b))
    var p1 = Point(x: p0.y &- 15, y: a &+ a)
    p1.x = a % 1
    var v5 = p1.y &+ p1.x
    for i in 1...6 {
        p1.x = p1.x &+ (p0.y &- 5) &* i
    }
    checkpoint(p0.y)  // STOP
    return b ^ v5
}
print("result", work(CommandLine.arguments.count &+ 41, 9))
