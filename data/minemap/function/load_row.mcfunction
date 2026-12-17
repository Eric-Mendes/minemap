# Copies entry number #n into minemap:tmp row
scoreboard players operation #index minemap.tmp = #n minemap.tmp
scoreboard players remove #index minemap.tmp 1
execute store result storage minemap:tmp args.index int 1 run scoreboard players get #index minemap.tmp
function minemap:load_index with storage minemap:tmp args
execute store result storage minemap:tmp row.id int 1 run scoreboard players get #n minemap.tmp
