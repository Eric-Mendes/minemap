function minemap:load_row
function minemap:list_print with storage minemap:tmp row
scoreboard players remove #n minemap.tmp 1
scoreboard players remove #left minemap.tmp 1
execute if score #left minemap.tmp matches 1.. if score #n minemap.tmp matches 1.. run function minemap:list_row
