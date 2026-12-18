# Usage (operators): /function minemap:tp {id:5}
$scoreboard players set #n minemap.tmp $(id)
execute store result score #total minemap.tmp run data get storage minemap:log entries
execute unless score #n minemap.tmp matches 1.. run return run tellraw @s {"text":"That entry does not exist.","color":"red"}
execute if score #n minemap.tmp > #total minemap.tmp run return run tellraw @s {"text":"That entry does not exist.","color":"red"}
function minemap:load_row
# Entries from the first minemap version only have whole coordinates
data modify storage minemap:tmp row.tx set from storage minemap:tmp row.x
data modify storage minemap:tmp row.ty set from storage minemap:tmp row.y
data modify storage minemap:tmp row.tz set from storage minemap:tmp row.z
execute if data storage minemap:tmp row.pos run data modify storage minemap:tmp row.tx set from storage minemap:tmp row.pos[0]
execute if data storage minemap:tmp row.pos run data modify storage minemap:tmp row.ty set from storage minemap:tmp row.pos[1]
execute if data storage minemap:tmp row.pos run data modify storage minemap:tmp row.tz set from storage minemap:tmp row.pos[2]
function minemap:tp_go with storage minemap:tmp row
