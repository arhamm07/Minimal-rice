-- Native Hyprland scrolling: horizontal columns, no plugin or extra process.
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
})
-- Arrows focus columns without jumping across monitors at the end of the tape.
-- These two bindings replace the stock horizontal focus bindings in hyprland.lua.
hl.bind("SUPER + left", hl.dsp.layout("focus l"))
hl.bind("SUPER + right", hl.dsp.layout("focus r"))
hl.bind("SUPER + SHIFT + left", hl.dsp.layout("swapcol l"))
hl.bind("SUPER + SHIFT + right", hl.dsp.layout("swapcol r"))
hl.bind("SUPER + J", hl.dsp.layout("center"))
hl.bind("SUPER + minus", hl.dsp.layout("colresize -conf"))
hl.bind("SUPER + equal", hl.dsp.layout("colresize +conf"))
hl.bind("SUPER + bracketleft", hl.dsp.layout("consume"))
hl.bind("SUPER + bracketright", hl.dsp.layout("expel"))
hl.bind("SUPER + F", hl.dsp.window.fullscreen({ mode = "fullscreen", action = "toggle" }))
-- Keep explicit monitor navigation separate from column navigation.
hl.bind("SUPER + ALT + left", hl.dsp.focus({ monitor = "l" }))
hl.bind("SUPER + ALT + right", hl.dsp.focus({ monitor = "r" }))
