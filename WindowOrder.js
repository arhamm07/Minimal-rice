function sorted(windows, recent, overview) {
    const ranks = new Map(recent.map((address, index) => [address, index]))
    function rank(w) {
        if (ranks.has(w.address)) return ranks.get(w.address)
        const id = w.lastIpcObject?.focusHistoryID ?? -1
        return recent.length + (id >= 0 ? id : 100000)
    }
    return windows.slice().sort((a,b) => {
        if (overview) {
            const diff = (a.workspace?.id ?? 0) - (b.workspace?.id ?? 0)
            if (diff) return diff
        }
        return rank(a) - rank(b)
    })
}

function next(index, delta, count) {
    return count ? (index + delta + count) % count : -1
}
