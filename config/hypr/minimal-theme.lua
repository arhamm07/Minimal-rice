-- Minimal Slate: static sage focus, no expensive decoration, brief motion.
-- Loaded instead of the stock LOOK AND FEEL/animation block.
hl.config({
    general = {
        gaps_in = 4, gaps_out = 8, border_size = 2,
        col = { active_border = "rgba(add7c7ff)", inactive_border = "rgba(34434dff)" },
        resize_on_border = false, allow_tearing = false, layout = "dwindle",
    },
    decoration = {
        rounding = 10, rounding_power = 2,
        active_opacity = 1.0, inactive_opacity = 1.0,
        shadow = { enabled = false }, blur = { enabled = false },
    },
    animations = { enabled = true },
})
hl.curve("minimalEase", { type = "bezier", points = { {0.2, 0.0}, {0.2, 1.0} } })
-- Disabled by default: no inherited long motion or continuously rendered angles.
hl.animation({ leaf = "global", enabled = false })
hl.animation({ leaf = "windows", enabled = true, speed = 1.5, bezier = "minimalEase", style = "popin 98%" })
hl.animation({ leaf = "windowsOut", enabled = true, speed = 1.0, bezier = "minimalEase", style = "popin 98%" })
hl.animation({ leaf = "windowsMove", enabled = true, speed = 1.2, bezier = "minimalEase" })
hl.animation({ leaf = "fade", enabled = true, speed = 1.2, bezier = "minimalEase" })
hl.animation({ leaf = "fadeOut", enabled = true, speed = 1.0, bezier = "minimalEase" })
hl.animation({ leaf = "layers", enabled = true, speed = 1.2, bezier = "minimalEase", style = "fade" })
hl.animation({ leaf = "layersOut", enabled = true, speed = 1.0, bezier = "minimalEase", style = "fade" })
hl.animation({ leaf = "workspaces", enabled = true, speed = 1.2, bezier = "minimalEase", style = "fade" })
hl.animation({ leaf = "border", enabled = true, speed = 1.0, bezier = "minimalEase" })
hl.animation({ leaf = "borderangle", enabled = false })
