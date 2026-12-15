-- Minimal Slate. After editing a module, run: hyprctl reload config-only
local dir = os.getenv("HOME") .. "/.config/hypr/"
dofile(dir .. "monitors.lua")
dofile(dir .. "settings.lua")
dofile(dir .. "minimal-theme.lua")
dofile(dir .. "keybinds.lua")
