# Called only by the dedicated lab CLI, never from a load tag.
execute unless data storage tlc_playlab:state {installed:1b} unless data storage tlc_playlab:state {installing:1b} in minecraft:overworld run function tlc_playlab:private/install
