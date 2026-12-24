local terminal = "kitty"
local fileManager = "thunar"
local tools = "$HOME/.config/quickshell/minimal/scripts/"

-- Only one launcher or clipboard picker per display.
local function picker(command)
    return hl.dsp.exec_cmd([=[/usr/bin/flock -n -E 0 -o "$XDG_RUNTIME_DIR/minimal-picker-$WAYLAND_DISPLAY.lock" ]=] .. command)
end

-- Applications and session
hl.bind("SUPER + Return", hl.dsp.exec_cmd(terminal)) -- Terminal · Kitty
hl.bind("SUPER + E", hl.dsp.exec_cmd(fileManager)) -- Files · Thunar
hl.bind("SUPER + Space", picker("/usr/bin/fuzzel")) -- Launcher · Fuzzel
hl.bind("SUPER + T", hl.dsp.exec_cmd("$HOME/.local/bin/qs ipc -c minimal call bar openPopup planner")) -- Daily tasks
hl.bind("SUPER + slash", hl.dsp.exec_cmd("$HOME/.local/bin/qs ipc -c minimal call bar openPopup shortcuts")) -- Keyboard shortcuts
hl.bind("SUPER + SHIFT + W", hl.dsp.exec_cmd("$HOME/.local/bin/qs ipc -c minimal call bar openPopup wallpaper")) -- Wallpaper and colors
hl.bind("SUPER + L", hl.dsp.exec_cmd("$HOME/.local/bin/minimal-lock")) -- Lock screen
hl.bind("SUPER + M", hl.dsp.exec_cmd(tools .. "logout.sh")) -- Log out
hl.bind("SUPER + W", hl.dsp.exec_cmd("wordcraft")) -- Wordcraft
hl.bind("SUPER + P", hl.dsp.exec_cmd("pdfcraft")) -- PDFcraft
hl.bind("SUPER + A", hl.dsp.exec_cmd("$HOME/.local/opt/panoply/Panoply.AppImage")) -- Panoply
hl.bind("SUPER + B", hl.dsp.exec_cmd("helium-browser")) -- Helium browser
hl.bind("SUPER + C", hl.dsp.exec_cmd("$HOME/.local/bin/wu")) -- wu
hl.bind("SUPER + O", hl.dsp.exec_cmd("obs")) -- OBS Studio
hl.bind("SUPER + Z", hl.dsp.exec_cmd("zoom")) -- Zoom

-- Windows
hl.bind("SUPER + Q", hl.dsp.window.close()) -- Close window
hl.bind("SUPER + V", hl.dsp.window.float({ action = "toggle" })) -- Toggle floating
hl.bind("SUPER + SHIFT + P", hl.dsp.window.pseudo()) -- Toggle pseudotiling
hl.bind("SUPER + F", hl.dsp.window.fullscreen({ mode = "fullscreen", action = "toggle" })) -- Toggle fullscreen
hl.bind("SUPER + left", hl.dsp.layout("focus l")) -- Focus left
hl.bind("SUPER + right", hl.dsp.layout("focus r")) -- Focus right
hl.bind("SUPER + up", hl.dsp.focus({ direction = "up" })) -- Focus above
hl.bind("SUPER + down", hl.dsp.focus({ direction = "down" })) -- Focus below
hl.bind("SUPER + mouse:272", hl.dsp.window.drag(),   { mouse = true }) -- Move window
hl.bind("SUPER + mouse:273", hl.dsp.window.resize(), { mouse = true }) -- Resize window

hl.bind("SUPER + Tab", hl.dsp.focus({ workspace = "previous" })) -- Previous workspace

-- Workspaces 1–10. Shift moves the focused window, 0 selects workspace 10.
for id = 1, 10 do
    local key = id % 10
    hl.bind("SUPER + " .. key, hl.dsp.focus({ workspace = id })) -- Switch workspace
    hl.bind("SUPER + SHIFT + " .. key, hl.dsp.window.move({ workspace = id })) -- Move window to workspace
end

-- Scratchpad
hl.bind("SUPER + S", hl.dsp.workspace.toggle_special("magic")) -- Toggle scratchpad
hl.bind("SUPER + SHIFT + S", hl.dsp.window.move({ workspace = "special:magic" })) -- Move to scratchpad

-- Monitors
hl.bind("SUPER + ALT + left", hl.dsp.focus({ monitor = "l" })) -- Focus left monitor
hl.bind("SUPER + ALT + right", hl.dsp.focus({ monitor = "r" })) -- Focus right monitor
hl.bind("SUPER + ALT + SHIFT + left", hl.dsp.window.move({ monitor = "l" })) -- Move to left monitor
hl.bind("SUPER + ALT + SHIFT + right", hl.dsp.window.move({ monitor = "r" })) -- Move to right monitor

-- Clipboard and notifications
hl.bind("SUPER + H", picker("/usr/bin/python3 " .. tools .. "clipboard.py pick")) -- Clipboard history
hl.bind("SUPER + SHIFT + H", picker("/usr/bin/python3 " .. tools .. "clipboard.py clear")) -- Clear clipboard history
hl.bind("SUPER + N", hl.dsp.exec_cmd("$HOME/.local/bin/qs ipc -c minimal call notifications toggleHistory")) -- Notification history
hl.bind("SUPER + SHIFT + N", hl.dsp.exec_cmd("$HOME/.local/bin/qs ipc -c minimal call notifications toggleDnd")) -- Do not disturb
-- Screenshots
hl.bind("Print", hl.dsp.exec_cmd("/usr/bin/python3 " .. tools .. "screenshot.py --notify region")) -- Screenshot region
hl.bind("SHIFT + Print", hl.dsp.exec_cmd("/usr/bin/python3 " .. tools .. "screenshot.py --notify window")) -- Screenshot window
hl.bind("SUPER + Print", hl.dsp.exec_cmd("/usr/bin/python3 " .. tools .. "screenshot.py --notify display")) -- Screenshot display

-- Audio and media
hl.bind("XF86AudioRaiseVolume", hl.dsp.exec_cmd("wpctl set-volume -l 1 @DEFAULT_AUDIO_SINK@ 5%+"), { locked = true, repeating = true }) -- Volume up
hl.bind("XF86AudioLowerVolume", hl.dsp.exec_cmd("wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-"), { locked = true, repeating = true }) -- Volume down
hl.bind("XF86AudioMute", hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle"), { locked = true, repeating = true }) -- Mute audio
hl.bind("XF86AudioMicMute", hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle"), { locked = true, repeating = true }) -- Mute microphone
hl.bind("XF86AudioNext", hl.dsp.exec_cmd("playerctl next"), { locked = true }) -- Next track
hl.bind("XF86AudioPause", hl.dsp.exec_cmd("playerctl play-pause"), { locked = true }) -- Play or pause
hl.bind("XF86AudioPlay", hl.dsp.exec_cmd("playerctl play-pause"), { locked = true }) -- Play or pause
hl.bind("XF86AudioPrev", hl.dsp.exec_cmd("playerctl previous"), { locked = true }) -- Previous track

-- Brightness and on-screen indicator
local function changeBrightness(step)
    local command = "brightnessctl -m -e4 -n2 set " .. step .. [=[ | while IFS=, read -r device class current percent maximum; do
        "$HOME/.local/bin/qs" ipc -c minimal call bar brightness "$current" "$maximum"
    done]=]
    return hl.dsp.exec_cmd(command)
end
hl.bind("XF86MonBrightnessUp", changeBrightness("5%+"), { locked = true, repeating = true }) -- Brightness up
hl.bind("XF86MonBrightnessDown", changeBrightness("5%-"), { locked = true, repeating = true }) -- Brightness down
