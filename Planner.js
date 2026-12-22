.pragma library

function load(text, day) {
    if (text === null) return { version: 1, nextId: 1, day, tasks: [], history: {} }
    const state = JSON.parse(text)
    const validDate = key => /^\d{4}-\d\d-\d\d$/.test(key)
    const validList = list => Array.isArray(list) && list.every(t =>
        Number.isInteger(t.id) && typeof t.title === "string" && typeof t.done === "boolean" &&
        Number.isInteger(t.minutes) && t.minutes >= -1 && t.minutes < 1440 &&
        ["priority", "remind", "notified"].every(k => typeof t[k] === "boolean"))
    if (state.version !== 1 || !Number.isInteger(state.nextId) || !validDate(state.day) || !validList(state.tasks)
        || !state.history || typeof state.history !== "object" || Array.isArray(state.history)
        || !Object.keys(state.history).every(k => validDate(k) && validList(state.history[k])))
        throw Error("Invalid checklist")
    return state
}

function advance(state, day, minute) {
    let changed = false
    const reminders = []
    if (state.day !== day) {
        if (state.tasks.length) state.history[state.day] = state.tasks
        // A timezone change can revisit a day. Keep today's routine and restore its checks by ID.
        const prior = state.history[day] || []
        state.tasks = state.tasks.map(t => {
            const previous = prior.find(item => item.id === t.id)
            return Object.assign({}, t, {
                done: previous?.done ?? false,
                notified: previous?.minutes === t.minutes && previous.notified
            })
        })
        delete state.history[day]
        state.day = day
        changed = true
    }
    for (const task of state.tasks) {
        if (task.remind && !task.done && !task.notified && task.minutes === minute) {
            reminders.push(task.title)
            task.notified = true
            changed = true
        }
    }
    return { changed, reminders }
}

function timeLabel(minutes) {
    if (minutes < 0) return ""
    return (Math.floor(minutes / 60) % 12 || 12) + ":" +
        ("0" + minutes % 60).slice(-2) + (minutes < 720 ? " AM" : " PM")
}
