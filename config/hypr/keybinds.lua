local terminal = "kitty"
local fileManager = "thunar"
local tools = "$HOME/.config/quickshell/minimal/scripts/"

-- Only one launcher or clipboard picker per display.
local function picker(command)
    return hl.dsp.exec_cmd([=[/usr/bin/flock -n -E 0 -o "$XDG_RUNTIME_DIR/minimal-picker-$WAYLAND_DISPLAY.lock" ]=] .. command)
end

-- Applications and session
hl.bind("SUPER + Return", hl.dsp.exec_cmd(terminal))
hl.bind("SUPER + E", hl.dsp.exec_cmd(fileManager))
hl.bind("SUPER + Space", picker("/usr/bin/fuzzel"))
hl.bind("SUPER + T", hl.dsp.exec_cmd("$HOME/.local/bin/qs ipc -c minimal call bar openPopup planner"))
hl.bind("SUPER + SHIFT + W", hl.dsp.exec_cmd("$HOME/.local/bin/qs ipc -c minimal call bar openPopup wallpaper"))
hl.bind("SUPER + L", hl.dsp.exec_cmd("$HOME/.local/bin/minimal-lock"))
hl.bind("SUPER + M", hl.dsp.exec_cmd(tools .. "logout.sh"))
hl.bind("SUPER + W", hl.dsp.exec_cmd("wordcraft"))
hl.bind("SUPER + P", hl.dsp.exec_cmd("pdfcraft"))
hl.bind("SUPER + A", hl.dsp.exec_cmd("$HOME/.local/opt/panoply/Panoply.AppImage"))
hl.bind("SUPER + B", hl.dsp.exec_cmd("helium-browser"))
hl.bind("SUPER + C", hl.dsp.exec_cmd("$HOME/.local/bin/wu"))
hl.bind("SUPER + O", hl.dsp.exec_cmd("obs"))
hl.bind("SUPER + Z", hl.dsp.exec_cmd("zoom"))

-- Windows
hl.bind("SUPER + Q", hl.dsp.window.close())
hl.bind("SUPER + V", hl.dsp.window.float({ action = "toggle" }))
hl.bind("SUPER + SHIFT + P", hl.dsp.window.pseudo())
hl.bind("SUPER + F", hl.dsp.window.fullscreen({ mode = "fullscreen", action = "toggle" }))
hl.bind("SUPER + left", hl.dsp.layout("focus l"))
hl.bind("SUPER + right", hl.dsp.layout("focus r"))
hl.bind("SUPER + up", hl.dsp.focus({ direction = "up" }))
hl.bind("SUPER + down", hl.dsp.focus({ direction = "down" }))
hl.bind("SUPER + mouse:272", hl.dsp.window.drag(),   { mouse = true })
hl.bind("SUPER + mouse:273", hl.dsp.window.resize(), { mouse = true })

hl.bind("SUPER + Tab", hl.dsp.focus({ workspace = "previous" }))

-- Workspaces 1–10. Shift moves the focused window, 0 selects workspace 10.
for id = 1, 10 do
    local key = id % 10
    hl.bind("SUPER + " .. key, hl.dsp.focus({ workspace = id }))
    hl.bind("SUPER + SHIFT + " .. key, hl.dsp.window.move({ workspace = id }))
end

hl.bind("SUPER + S", hl.dsp.workspace.toggle_special("magic"))
hl.bind("SUPER + SHIFT + S", hl.dsp.window.move({ workspace = "special:magic" }))

-- Monitors
hl.bind("SUPER + ALT + left", hl.dsp.focus({ monitor = "l" }))
hl.bind("SUPER + ALT + right", hl.dsp.focus({ monitor = "r" }))
hl.bind("SUPER + ALT + SHIFT + left", hl.dsp.window.move({ monitor = "l" }))
hl.bind("SUPER + ALT + SHIFT + right", hl.dsp.window.move({ monitor = "r" }))

-- Clipboard, notifications and screenshots
hl.bind("SUPER + H", picker("/usr/bin/python3 " .. tools .. "clipboard.py pick"))
hl.bind("SUPER + SHIFT + H", picker("/usr/bin/python3 " .. tools .. "clipboard.py clear"))
hl.bind("SUPER + N", hl.dsp.exec_cmd("$HOME/.local/bin/qs ipc -c minimal call notifications toggleHistory"))
hl.bind("SUPER + SHIFT + N", hl.dsp.exec_cmd("$HOME/.local/bin/qs ipc -c minimal call notifications toggleDnd"))
hl.bind("Print", hl.dsp.exec_cmd("/usr/bin/python3 " .. tools .. "screenshot.py region"))
hl.bind("SHIFT + Print", hl.dsp.exec_cmd("/usr/bin/python3 " .. tools .. "screenshot.py window"))
hl.bind("SUPER + Print", hl.dsp.exec_cmd("/usr/bin/python3 " .. tools .. "screenshot.py display"))

-- Audio and media
hl.bind("XF86AudioRaiseVolume", hl.dsp.exec_cmd("wpctl set-volume -l 1 @DEFAULT_AUDIO_SINK@ 5%+"), { locked = true, repeating = true })
hl.bind("XF86AudioLowerVolume", hl.dsp.exec_cmd("wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-"), { locked = true, repeating = true })
hl.bind("XF86AudioMute", hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle"), { locked = true, repeating = true })
hl.bind("XF86AudioMicMute", hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle"), { locked = true, repeating = true })
hl.bind("XF86AudioNext", hl.dsp.exec_cmd("playerctl next"), { locked = true })
hl.bind("XF86AudioPause", hl.dsp.exec_cmd("playerctl play-pause"), { locked = true })
hl.bind("XF86AudioPlay", hl.dsp.exec_cmd("playerctl play-pause"), { locked = true })
hl.bind("XF86AudioPrev", hl.dsp.exec_cmd("playerctl previous"), { locked = true })

-- Brightness and on-screen indicator
local function changeBrightness(step)
    local command = "brightnessctl -m -e4 -n2 set " .. step .. [=[ | while IFS=, read -r device class current percent maximum; do
        "$HOME/.local/bin/qs" ipc -c minimal call bar brightness "$current" "$maximum"
    done]=]
    return hl.dsp.exec_cmd(command)
end
hl.bind("XF86MonBrightnessUp", changeBrightness("5%+"), { locked = true, repeating = true })
hl.bind("XF86MonBrightnessDown", changeBrightness("5%-"), { locked = true, repeating = true })
