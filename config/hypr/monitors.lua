local external, laptop = "HDMI-A-1", "eDP-1"
hl.monitor({ output = "", mode = "preferred", position = "auto", scale = "auto" })

-- External display is the main origin on the left; laptop is on its right.
hl.monitor({ output = external, mode = "1920x1080@60", position = "0x0", scale = 1 })
hl.monitor({ output = laptop, mode = "1920x1080@60", position = "1920x0", scale = 1.25 })

-- Keep workspace IDs stable across dock changes. Update rules only on a change.
local lastLayout
local function setWorkspaceRules(left, right)
    local layout = left .. ":" .. right
    if layout == lastLayout then return end
    for id = 1, 10 do
        hl.workspace_rule({
            workspace = tostring(id),
            monitor = id <= 5 and left or right,
            persistent = true,
            default = id == 1 or (id == 6 and left ~= right),
        })
    end
    lastLayout = layout
end

local function displayPair()
    local hdmi, panel = hl.get_monitor(external), hl.get_monitor(laptop)
    local a = hdmi and hdmi.enabled and external or nil
    local b = panel and panel.enabled and laptop or nil
    return a or b, b or a
end

-- At cold start outputs may not exist yet.
local first, second = displayPair()
setWorkspaceRules(first or external, second or laptop)

local pending, starting
local function settleDisplays()
    pending = nil
    local left, right = displayPair()
    if not left then return end
    setWorkspaceRules(left, right)
    -- Move whole workspaces, with visible workspaces last. Leave special IDs alone.
    for _, visible in ipairs({false, true}) do
        for id = 1, 10 do
            local ws = hl.get_workspace(id)
            local target = id <= 5 and left or right
            if ws and ws.visible == visible and ws.monitor and ws.monitor.name ~= target then
                hl.dispatch(hl.dsp.workspace.move({ workspace = id, monitor = target }))
            end
        end
    end
    if starting and left == external then
        hl.dispatch(hl.dsp.focus({ monitor = external }))
    end
    starting = false
end

local function scheduleDisplays()
    if pending then pending:set_enabled(false) end
    -- If both outputs are already present at login, focus HDMI on the next tick.
    -- Keep debouncing incomplete layouts and subsequent hotplug events.
    local left, right = displayPair()
    local ready = starting and left == external and right == laptop
    pending = hl.timer(settleDisplays, { timeout = ready and 1 or 350, type = "oneshot" })
end
hl.on("hyprland.start", function() starting = true; scheduleDisplays() end)
hl.on("monitor.added", scheduleDisplays)
hl.on("monitor.removed", scheduleDisplays)
