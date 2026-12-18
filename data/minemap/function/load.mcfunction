scoreboard objectives add log_biome trigger
scoreboard objectives add log_structure trigger
scoreboard objectives add log_list trigger
scoreboard objectives add log_tp trigger
scoreboard objectives add log_spot trigger
scoreboard objectives add minemap.id dummy
scoreboard objectives add minemap.tmp dummy
scoreboard objectives add minemap.config dummy
scoreboard objectives add minemap.x dummy
scoreboard objectives add minemap.y dummy
scoreboard objectives add minemap.z dummy
scoreboard players set #10 minemap.config 10
# Teleport is open to everyone until an operator runs minemap:teleport_off
execute unless score #tp_everyone minemap.config matches 0..1 run scoreboard players set #tp_everyone minemap.config 1
