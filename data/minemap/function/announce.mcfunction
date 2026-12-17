# Tells everyone about a new biome or structure. The name is read from storage
# with an nbt text component, so it is shown as plain text.
$tellraw @a ["Player ",{"selector":"@s"}," found $(article) ",{"storage":"minemap:tmp","nbt":"row.name"}," $(type) at $(x);$(y);$(z) ",{"text":"[Teleport]","color":"aqua","click_event":{"action":"run_command","command":"/trigger log_tp set $(id)"},"hover_event":{"action":"show_text","value":"Go to #$(id) in $(dimension)"}}]
