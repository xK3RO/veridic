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
    var p1 = Point(x: a &* 7, y: a &+ b)
    p1.y = b / 20
    p1.x = p1.x &+ p1.y
    let n5 = p1.x &+ p1.x
    p1.y = mix(b, n5)
    checkpoint(p1.x)  // STOP
    return n5 ^ n5
}
print("result", work(CommandLine.arguments.count &+ 4, 13))
