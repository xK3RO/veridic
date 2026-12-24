@inline(never)
func checkpoint(_ value: Int) {
    print("checkpoint", value)
}

@inline(never)
func work(_ start: Int, _ count: Int) -> Int {
    let doubled = start * 2
    let unused = start + 100
    var total = 0
    for i in 1...count {
        total += i * doubled
    }
    let isBig = total > 50
    let half = Double(total) / 2
    checkpoint(total)  // STOP
    return isBig ? total + doubled : Int(half)
}

print("result", work(CommandLine.arguments.count + 2, 4))
