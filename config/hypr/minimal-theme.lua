hl.config({
    general = {
        gaps_in = 4, gaps_out = 8, border_size = 2,
        col = { active_border = "rgba(add7c7ff)", inactive_border = "rgba(34434dff)" },
        resize_on_border = false, allow_tearing = false,
    },
    decoration = {
        rounding = 10, rounding_power = 2,
        active_opacity = 1.0, inactive_opacity = 1.0,
        shadow = { enabled = false }, blur = { enabled = false },
    },
    animations = { enabled = true },
    misc = {
        disable_hyprland_logo = true,
        disable_splash_rendering = true,
        background_color = "rgba(151b21ff)",
    },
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
-- Decelerate without overshoot. Only the named panels scale.
hl.curve("panelEase", { type = "bezier", points = { {0.22, 0.1}, {0.25, 1.0} } })
hl.animation({ leaf = "layersIn", enabled = true, speed = 1.7, bezier = "panelEase", style = "fade" })
hl.layer_rule({
    name = "minimal-widget-motion",
    match = { namespace = "^minimal-(popup|notification-history|notifications|level)$" },
    animation = "popin 91%",
})
for _, leaf in ipairs({ "workspaces", "workspacesIn", "workspacesOut" }) do
    hl.animation({ leaf = leaf, enabled = true, speed = 1.8, bezier = "panelEase", style = "slidefade 14%" })
end
hl.animation({ leaf = "border", enabled = true, speed = 1.0, bezier = "minimalEase" })
hl.animation({ leaf = "borderangle", enabled = false })
