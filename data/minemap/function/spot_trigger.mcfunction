# /trigger log_spot: saves where the player stands, named after the item in
# their main hand (rename it in an anvil first, e.g. a Name Tag called Home).
data remove storage minemap:tmp new
data modify storage minemap:tmp new.name set from entity @s SelectedItem.components."minecraft:custom_name"
execute unless data storage minemap:tmp new.name run return run tellraw @s {"text":"Hold an item renamed in an anvil (for example a Name Tag called Home), then try again.","color":"red"}
# A plain name is stored as a string; a styled one as a compound with "text"
execute if data storage minemap:tmp new.name{} run data modify storage minemap:tmp new.name set from storage minemap:tmp new.name.text
execute if data storage minemap:tmp new.name{} run return run tellraw @s {"text":"That item's name cannot be used. Rename it in an anvil and try again.","color":"red"}
data modify storage minemap:tmp new.type set value "spot"
function minemap:save
