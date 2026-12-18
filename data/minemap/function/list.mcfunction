# Shows 10 entries per page, newest first. Page number = log_list score.
execute store result score #total minemap.tmp run data get storage minemap:log entries
execute if score #total minemap.tmp matches ..0 run return run tellraw @s {"text":"Nothing has been logged yet.","color":"red"}
# First entry of this page = total - (page - 1) * 10
scoreboard players operation #skip minemap.tmp = @s log_list
scoreboard players remove #skip minemap.tmp 1
scoreboard players operation #skip minemap.tmp *= #10 minemap.config
scoreboard players operation #n minemap.tmp = #total minemap.tmp
scoreboard players operation #n minemap.tmp -= #skip minemap.tmp
execute unless score #n minemap.tmp matches 1.. run return run tellraw @s {"text":"That page does not exist.","color":"red"}
scoreboard players set #left minemap.tmp 10
tellraw @s ["",{"text":"--- minemap: page ","color":"gold"},{"score":{"name":"@s","objective":"log_list"},"color":"gold"},{"text":" ---","color":"gold"}]
function minemap:list_row
# Link to the next page when older entries remain
execute unless score #n minemap.tmp matches 1.. run return 1
execute store result storage minemap:tmp next.page int 1 run scoreboard players add @s log_list 1
function minemap:list_next with storage minemap:tmp next
