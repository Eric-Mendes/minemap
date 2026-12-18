execute unless score #tp_everyone minemap.config matches 1 run return run tellraw @s {"text":"Teleporting is limited to operators on this world.","color":"red"}
execute store result storage minemap:tmp args.id int 1 run scoreboard players get @s log_tp
function minemap:tp with storage minemap:tmp args
