# /trigger log_spot: saves where the player stands, named after the first page
# of the Book and Quill in their main hand.
data remove storage minemap:tmp new
data modify storage minemap:tmp new.name set from entity @s SelectedItem.components."minecraft:writable_book_content".pages[0]
execute unless data storage minemap:tmp new.name run return run tellraw @s {"text":"Write the spot's name on the first page of a Book and Quill, hold it, then try again.","color":"red"}
# A page is stored as a string, or as {raw:"...",filtered:"..."}
execute if data storage minemap:tmp new.name{} run data modify storage minemap:tmp new.name set from storage minemap:tmp new.name.raw
execute if data storage minemap:tmp new.name{} run return run tellraw @s {"text":"That page cannot be read. Rewrite it and try again.","color":"red"}
execute if data storage minemap:tmp new{name:""} run return run tellraw @s {"text":"The first page is empty. Write the spot's name on it, then try again.","color":"red"}
# Keep names short enough for chat. data get on a string gives its length.
execute store result score #len minemap.tmp run data get storage minemap:tmp new.name
execute if score #len minemap.tmp matches 51.. run data modify storage minemap:tmp new.name set string storage minemap:tmp new.name 0 50
data modify storage minemap:tmp new.type set value "spot"
function minemap:save
