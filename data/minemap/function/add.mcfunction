# Logs one entry with a fixed name. Called by detect_biome, detect_structure
# and the operator commands biome, structure and spot.
# Usage: function minemap:add {type:"biome",article:"a",name:"Badlands"}
$data modify storage minemap:tmp new set value {type:"$(type)",article:"$(article)",name:"$(name)"}
function minemap:save
