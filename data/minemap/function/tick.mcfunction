scoreboard players enable @a log_biome
scoreboard players enable @a log_structure
scoreboard players enable @a log_list
scoreboard players enable @a log_tp
scoreboard players enable @a log_spot
execute as @a[scores={log_biome=1..}] at @s run function minemap:detect_biome
execute as @a[scores={log_structure=1..}] at @s run function minemap:detect_structure
execute as @a[scores={log_list=1..}] run function minemap:list
execute as @a[scores={log_tp=1..}] at @s run function minemap:tp_trigger
execute as @a[scores={log_spot=1..}] at @s run function minemap:spot_trigger
scoreboard players set @a[scores={log_biome=1..}] log_biome 0
scoreboard players set @a[scores={log_structure=1..}] log_structure 0
scoreboard players set @a[scores={log_list=1..}] log_list 0
scoreboard players set @a[scores={log_tp=1..}] log_tp 0
scoreboard players set @a[scores={log_spot=1..}] log_spot 0
