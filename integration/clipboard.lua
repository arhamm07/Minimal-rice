-- Clipboard history
hl.bind("SUPER + H", picker("$HOME/.local/bin/qs ipc -c minimal call bar openPopup clipboard")) -- Clipboard history
hl.bind("SUPER + SHIFT + H", picker("$HOME/.local/bin/qs ipc -c minimal call bar openPopup clearClipboard")) -- Clear clipboard history
