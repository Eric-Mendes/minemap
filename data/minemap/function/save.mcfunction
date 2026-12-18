# Saves minemap:tmp new ({type, name, article}) at the player's position and
# announces it. Not a macro on purpose: names typed by players must never be
# pasted into a command, only copied with "set from".
execute unless score @s minemap.id matches 1.. run function minemap:new_id
execute store result score @s minemap.x run data get entity @s Pos[0]
execute store result score @s minemap.y run data get entity @s Pos[1]
execute store result score @s minemap.z run data get entity @s Pos[2]
data modify storage minemap:log entries append value {}
data modify storage minemap:log entries[-1].type set from storage minemap:tmp new.type
data modify storage minemap:log entries[-1].name set from storage minemap:tmp new.name
execute store result storage minemap:log entries[-1].x int 1 run scoreboard players get @s minemap.x
execute store result storage minemap:log entries[-1].y int 1 run scoreboard players get @s minemap.y
execute store result storage minemap:log entries[-1].z int 1 run scoreboard players get @s minemap.z
execute store result storage minemap:log entries[-1].player int 1 run scoreboard players get @s minemap.id
data modify storage minemap:log entries[-1].dimension set from entity @s Dimension
data modify storage minemap:log entries[-1].pos set from entity @s Pos
# Announce it, with a teleport button
data modify storage minemap:tmp row set from storage minemap:log entries[-1]
execute store result storage minemap:tmp row.id int 1 run data get storage minemap:log entries
data modify storage minemap:tmp row.article set from storage minemap:tmp new.article
execute if data storage minemap:tmp row{type:"spot"} run return run function minemap:announce_spot with storage minemap:tmp row
function minemap:announce with storage minemap:tmp row
