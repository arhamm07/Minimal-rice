#!/bin/sh
# Run from the logged-in desktop. Only the two SDDM files require sudo.
set -eu
cd "$(dirname "$0")/.."
family='JetBrainsMono Nerd Font'
test "$(fc-match -f '%{family[0]}' "$family")" = "$family" || {
    echo 'Install JetBrainsMono Nerd Font before applying this theme.' >&2
    exit 1
}
theme=/usr/share/sddm/themes/minimal-slate/Main.qml
conf=/etc/sddm.conf.d/90-minimal-slate.conf
test -f "$theme" && test -f "$conf" && grep -qx 'Current=minimal-slate' "$conf" || {
    echo 'This helper expects an existing Minimal Slate SDDM installation.' >&2
    exit 1
}
umask 077
state="${XDG_STATE_HOME:-$HOME/.local/state}/minimal-slate"
mkdir -p "$state"
backup=$(mktemp -d "$state/desktop-fonts-XXXXXX")
echo "Saved previous settings in $backup"
cp "$theme" "$conf" "$backup/"
for key in font-name monospace-font-name document-font-name; do
    gsettings get org.gnome.desktop.interface "$key" > "$backup/$key"
done
for key in font-name monospace-font-name document-font-name; do
    size=11
    if [ "$key" = font-name ]; then size=10; fi
    gsettings set org.gnome.desktop.interface "$key" "$family $size"
    test "$(gsettings get org.gnome.desktop.interface "$key")" = "'$family $size'"
done
sed 's/^Font=.*/Font=JetBrainsMono Nerd Font/' "$conf" > "$backup/new.conf"
sudo install -m 0644 integration/sddm-minimal-slate/Main.qml "$theme"
sudo install -m 0644 "$backup/new.conf" "$conf"
cmp integration/sddm-minimal-slate/Main.qml "$theme"
cmp "$backup/new.conf" "$conf"
echo 'Desktop and SDDM font settings verified. No session restart performed.'
