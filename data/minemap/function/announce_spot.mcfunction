# Tells everyone about a newly saved spot. The name was typed by a player, so
# it is only ever shown through an nbt text component, never pasted in.
$tellraw @a ["Player ",{"selector":"@s"}," saved ",{"storage":"minemap:tmp","nbt":"row.name","color":"green"}," at $(x);$(y);$(z) ",{"text":"[Teleport]","color":"aqua","click_event":{"action":"run_command","command":"/trigger log_tp set $(id)"},"hover_event":{"action":"show_text","value":"Go to #$(id) in $(dimension)"}}]
