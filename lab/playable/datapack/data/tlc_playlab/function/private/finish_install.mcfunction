execute unless data storage tlc_playlab:state {installing:1b} run return 0
# An installation is not marked usable until CLI verifies the witness.
execute in minecraft:overworld run function tlc_playlab:build_hub
execute in minecraft:overworld run function tlc_playlab:build_station
execute in minecraft:overworld run setworldspawn 0 71 0
gamerule spawnRadius 0
gamerule doMobSpawning false
gamerule doDaylightCycle false
execute in minecraft:overworld run time set day
scoreboard objectives add tlc_lab dummy
data modify storage tlc_playlab:state version set value 1
data modify storage tlc_playlab:state installed set value 1b
data remove storage tlc_playlab:state installing
