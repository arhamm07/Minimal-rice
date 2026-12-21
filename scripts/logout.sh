#!/bin/sh
set -eu
# Direct TTY launches also activate graphical-session.target. Check the compositor unit.
managed=$(systemctl --user list-units --no-legend --no-pager --state=active,activating 'wayland-wm@*.service')
if [ -n "$managed" ]; then
    exec uwsm stop
fi
: "${HYPRLAND_INSTANCE_SIGNATURE:?No Hyprland instance selected}"
exec hyprctl dispatch 'hl.dsp.exit()'
