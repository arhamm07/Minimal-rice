-- Active physical arrangement: external left/main, laptop right/secondary.
-- Keep the existing generic monitor fallback before these specific rules.
hl.monitor({ output = "HDMI-A-1", mode = "1920x1080@60", position = "0x0", scale = 1 })
hl.monitor({ output = "eDP-1", mode = "1920x1080@60", position = "1920x0", scale = 1.25 })

for id = 1, 10 do
    hl.workspace_rule({
        workspace = tostring(id),
        monitor = id <= 5 and "HDMI-A-1" or "eDP-1",
        persistent = true,
        default = id == 1 or id == 6,
    })
end

hl.on("hyprland.start", function()
    if hl.get_monitor("HDMI-A-1") then
        hl.dispatch(hl.dsp.focus({ monitor = "HDMI-A-1" }))
    end
end)

-- These rules are already present in ~/.config/hypr/hyprland.lua.
-- Reference only: do not include this file again without removing duplicate rules.
