-- On-demand workflow tools. Keep existing Super+V floating-window binding.
local tools = "$HOME/.config/quickshell/minimal/scripts/"
hl.bind("Print", hl.dsp.exec_cmd("/usr/bin/python3 " .. tools .. "screenshot.py region"))
hl.bind("SHIFT + Print", hl.dsp.exec_cmd("/usr/bin/python3 " .. tools .. "screenshot.py window"))
hl.bind("SUPER + Print", hl.dsp.exec_cmd("/usr/bin/python3 " .. tools .. "screenshot.py display"))
hl.bind("SUPER + H", hl.dsp.exec_cmd("/usr/bin/python3 " .. tools .. "clipboard.py pick"))
hl.bind("SUPER + SHIFT + H", hl.dsp.exec_cmd("/usr/bin/python3 " .. tools .. "clipboard.py clear"))
hl.bind("SUPER + N", hl.dsp.exec_cmd("$HOME/.local/bin/qs ipc -c minimal call notifications toggleHistory"))
hl.bind("SUPER + SHIFT + N", hl.dsp.exec_cmd("$HOME/.local/bin/qs ipc -c minimal call notifications toggleDnd"))
