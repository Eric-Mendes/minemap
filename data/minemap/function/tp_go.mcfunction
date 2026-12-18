# Slow falling avoids fall damage if the entry was logged in mid-air
effect give @s minecraft:slow_falling 10 0 true
$execute in $(dimension) run tp @s $(tx) $(ty) $(tz)
$tellraw @s ["Teleported to #$(id) ",{"storage":"minemap:tmp","nbt":"row.name"}," ($(type))"]
