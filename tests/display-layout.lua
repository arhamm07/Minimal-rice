-- Simulate connector changes without touching a running session.
local hdmi, panel = "HDMI-A-1", "eDP-1"
local screens, rules, events, workspaces = {}, {}, {}, {}
local moves, focus, timer = 0, nil, nil
local function identity(value) return value end
hl = {
    monitor = function() end,
    get_monitor = function(name) return screens[name] end,
    get_workspace = function(id) return workspaces[id] end,
    workspace_rule = function(rule) rules[tonumber(rule.workspace)] = rule end,
    on = function(name, fn) events[name] = fn end,
    timer = function(fn, opts)
        assert(opts.type == "oneshot")
        timer = {timeout=opts.timeout, fire=fn, enabled=true, set_enabled=function(self, v) self.enabled=v end}
        return timer
    end,
    dsp = {workspace={move=identity}, focus=identity},
    dispatch = function(action)
        assert(screens[action.monitor].enabled)
        if action.workspace then
            moves = moves + 1
            workspaces[action.workspace].monitor = screens[action.monitor]
        else focus = action.monitor end
    end,
}
local function check(left, right)
    assert(timer.enabled)
    timer.fire()
    for i=1,10 do
        local expected = i <= 5 and left or right
        assert(rules[i].persistent and rules[i].monitor == expected)
        assert(rules[i].default == (i == 1 or (i == 6 and left ~= right)))
        assert(workspaces[i].monitor.name == expected and workspaces[i].window == i)
    end
end
dofile("config/hypr/monitors.lua")
screens[panel] = {name=panel, enabled=true}
for i=1,10 do workspaces[i]={visible=i==1, monitor=screens[panel], window=i} end
events["hyprland.start"]()
assert(timer.timeout == 350)
check(panel,panel)
assert(moves==0 and not focus)
screens[hdmi]={name=hdmi, enabled=true}
events["monitor.added"]()
check(hdmi,panel)
assert(moves==5 and not focus)
events["monitor.added"]()
check(hdmi,panel)
assert(moves==5)
screens[hdmi]=nil
events["monitor.removed"]()
check(panel,panel)
assert(moves==10)
screens[hdmi]={name=hdmi, enabled=true}
events["monitor.added"]()
local old=timer
screens[panel].enabled=false
events["monitor.removed"]()
assert(not old.enabled)
check(hdmi,hdmi)
screens[panel].enabled=true
events["monitor.added"]()
assert(timer.timeout == 350)
check(hdmi,panel)
events["hyprland.start"]()
assert(timer.timeout == 1)
check(hdmi,panel)
assert(focus==hdmi)
print("Display simulations passed")
