-- Add once to ~/.config/hypr/hyprland.lua. Super+W toggles on focused display.
hl.bind("SUPER + W", hl.dsp.exec_cmd("$HOME/.local/bin/qs ipc -c minimal call bar openPopup wallpaper"))
