# Only operators can teleport, with /function minemap:tp {id:5}
scoreboard players set #tp_everyone minemap.config 0
tellraw @s "minemap: only operators can teleport"
