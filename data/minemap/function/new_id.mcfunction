# Gives each player a number, so the exporter can find their name
scoreboard players add #last minemap.id 1
scoreboard players operation @s minemap.id = #last minemap.id
