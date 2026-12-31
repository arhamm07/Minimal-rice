hl.env("XCURSOR_SIZE", "24")
hl.env("XCURSOR_THEME", "Bibata-Modern-Ice")
hl.env("QT_QPA_PLATFORMTHEME", "gtk3")
hl.env("HYPRCURSOR_SIZE", "24")

hl.config({
    general = { layout = "scrolling" },
    scrolling = {
        column_width = 0.5,
        fullscreen_on_one_column = true,
        focus_fit_method = 1,
        follow_focus = 2,
        explicit_column_widths = "0.333, 0.5, 0.667, 1.0",
        wrap_focus = false,
        wrap_swapcol = false,
    },
    layers = { allow_new_top_layers_over_existing_fullscreen = true },
})

hl.window_rule({
    name = "suppress-maximize-events",
    match = { class = ".*" },
    suppress_event = "maximize",
})

hl.window_rule({
    name = "fix-xwayland-drags",
    match = {
        class = "^$", title = "^$", xwayland = true,
        float = true, fullscreen = false, pin = false,
    },
    no_focus = true,
})

hl.window_rule({
    name = "move-hyprland-run",
    match = { class = "hyprland-run" },
    move = "20 monitor_h-120",
    float = true,
})

-- Keep file operations out of the scrolling columns. Let transient dialogs
-- use their parent for placement instead of forcing them to the monitor center.
local thunarClass = "^(org[.]xfce[.])?[Tt]hunar$"
hl.window_rule({
    name = "thunar-dialogs",
    match = { class = thunarClass, modal = true },
    float = true,
})

-- Some GTK dialogs and progress windows do not set the modal flag.
hl.window_rule({
    name = "thunar-file-operations",
    match = {
        class = thunarClass,
        initial_title = '^(Rename ".*"|Rename Multiple Files|Bulk Rename|Create New (Folder|File)|Create Folder|Create Document from template ".*"|File Operation Progress|Confirm to replace files|Move to Trash|Empty Trash|Delete Files?|Open With|Thunar Preferences|.* - Properties|Extract( Here| To)?|Extracting|Extracting .*[.][.][.]|Extracting .*…)$',
    },
    float = true,
})

-- GTK remembers one picker size across displays with different scales.
hl.window_rule({
    name = "file-picker-bounds",
    match = {
        float = true,
        initial_title = "^(Open|Open Files?|Open Folders?|Open Directory|(Choose|Select) (an? )?(Files?|Folders?|Directory)|Save As|Save File)$",
    },
    size = "min(window_w,monitor_w*0.78) min(window_h,monitor_h*0.94)",
})
