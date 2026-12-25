local rules = {}
hl = {monitor = function(rule) table.insert(rules, rule) end}
dofile("config/hypr/monitors.lua")
assert(#rules == 1)
local rule = rules[1]
assert(rule.output == "" and rule.mode == "preferred")
assert(rule.position == "auto" and rule.scale == "auto")
