execute unless data storage tlc_playlab:state {installed:1b,version:1} run return 0
# Server-only witnesses, never claim human interaction from these readings.
scoreboard players set #flow tlc_lab 0
scoreboard players set #upstream tlc_lab 0
scoreboard players set #downstream tlc_lab 0
scoreboard players set #wheel tlc_lab 0
scoreboard players set #clutchoff tlc_lab 0
scoreboard players set #clutchon tlc_lab 0
execute if block 100 72 0 create:water_wheel[facing=east] run scoreboard players set #wheel tlc_lab 1
execute if block 102 72 0 create:clutch[axis=x,powered=false] run scoreboard players set #clutchoff tlc_lab 1
execute if block 102 72 0 create:clutch[axis=x,powered=true] run scoreboard players set #clutchon tlc_lab 1
execute store result score #flow tlc_lab run data get block 100 72 0 FlowScore 1
execute store result score #upstream tlc_lab run data get block 101 72 0 Speed 1
execute store result score #downstream tlc_lab run data get block 103 72 0 Speed 1
