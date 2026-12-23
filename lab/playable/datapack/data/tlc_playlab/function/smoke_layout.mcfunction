execute unless data storage tlc_playlab:state {installed:1b,version:1} run return 0
# Exact bounded sample: spawn, pads, clear two-block approach, signs and reset sentinels. No simulated players.
scoreboard players set #hub_layout tlc_lab 0
scoreboard players set #station_layout tlc_lab 0
execute if block 0 70 0 minecraft:smooth_stone if block 0 71 0 minecraft:air if block 0 72 0 minecraft:air run scoreboard players add #hub_layout tlc_lab 1
execute if block 1 70 0 minecraft:smooth_stone if block 1 71 0 minecraft:air if block 1 72 0 minecraft:air run scoreboard players add #hub_layout tlc_lab 1
execute if block 2 70 0 minecraft:smooth_stone if block 2 71 0 minecraft:air if block 2 72 0 minecraft:air run scoreboard players add #hub_layout tlc_lab 1
execute if block 3 70 0 minecraft:smooth_stone if block 3 71 0 minecraft:air if block 3 72 0 minecraft:air run scoreboard players add #hub_layout tlc_lab 1
execute if block 4 70 0 minecraft:smooth_stone if block 4 71 0 minecraft:air if block 4 72 0 minecraft:air run scoreboard players add #hub_layout tlc_lab 1
execute if block 5 70 0 minecraft:gold_block if block 5 71 0 minecraft:air if block 5 72 0 minecraft:air run scoreboard players add #hub_layout tlc_lab 1
execute if block -4 70 0 minecraft:smooth_stone if block -4 71 0 minecraft:air if block -4 72 0 minecraft:air run scoreboard players add #hub_layout tlc_lab 1
execute if block 5 71 -1 minecraft:oak_sign[rotation=0] run scoreboard players add #hub_layout tlc_lab 1
execute if block 0 71 -3 minecraft:oak_sign[rotation=0] run scoreboard players add #hub_layout tlc_lab 1
execute if block 94 70 8 minecraft:gold_block if block 94 71 8 minecraft:air if block 94 72 8 minecraft:air run scoreboard players add #station_layout tlc_lab 1
execute if block 95 70 8 minecraft:smooth_stone if block 95 71 8 minecraft:air if block 95 72 8 minecraft:air run scoreboard players add #station_layout tlc_lab 1
execute if block 96 70 8 minecraft:smooth_stone if block 96 71 8 minecraft:air if block 96 72 8 minecraft:air run scoreboard players add #station_layout tlc_lab 1
execute if block 97 70 8 minecraft:smooth_stone if block 97 71 8 minecraft:air if block 97 72 8 minecraft:air run scoreboard players add #station_layout tlc_lab 1
execute if block 98 70 8 minecraft:smooth_stone if block 98 71 8 minecraft:air if block 98 72 8 minecraft:air run scoreboard players add #station_layout tlc_lab 1
execute if block 99 70 8 minecraft:smooth_stone if block 99 71 8 minecraft:air if block 99 72 8 minecraft:air run scoreboard players add #station_layout tlc_lab 1
execute if block 100 70 8 minecraft:smooth_stone if block 100 71 8 minecraft:air if block 100 72 8 minecraft:air run scoreboard players add #station_layout tlc_lab 1
execute if block 101 70 8 minecraft:smooth_stone if block 101 71 8 minecraft:air if block 101 72 8 minecraft:air run scoreboard players add #station_layout tlc_lab 1
execute if block 102 70 8 minecraft:smooth_stone if block 102 71 8 minecraft:air if block 102 72 8 minecraft:air run scoreboard players add #station_layout tlc_lab 1
execute if block 103 70 8 minecraft:smooth_stone if block 103 71 8 minecraft:air if block 103 72 8 minecraft:air run scoreboard players add #station_layout tlc_lab 1
execute if block 104 70 8 minecraft:smooth_stone if block 104 71 8 minecraft:air if block 104 72 8 minecraft:air run scoreboard players add #station_layout tlc_lab 1
execute if block 105 70 8 minecraft:smooth_stone if block 105 71 8 minecraft:air if block 105 72 8 minecraft:air run scoreboard players add #station_layout tlc_lab 1
execute if block 106 70 8 minecraft:smooth_stone if block 106 71 8 minecraft:air if block 106 72 8 minecraft:air run scoreboard players add #station_layout tlc_lab 1
execute if block 107 70 8 minecraft:smooth_stone if block 107 71 8 minecraft:air if block 107 72 8 minecraft:air run scoreboard players add #station_layout tlc_lab 1
execute if block 108 70 8 minecraft:smooth_stone if block 108 71 8 minecraft:air if block 108 72 8 minecraft:air run scoreboard players add #station_layout tlc_lab 1
execute if block 109 70 8 minecraft:smooth_stone if block 109 71 8 minecraft:air if block 109 72 8 minecraft:air run scoreboard players add #station_layout tlc_lab 1
execute if block 110 70 8 minecraft:redstone_block if block 110 71 8 minecraft:air if block 110 72 8 minecraft:air run scoreboard players add #station_layout tlc_lab 1
execute if block 102 70 3 minecraft:smooth_stone if block 102 71 3 minecraft:air if block 102 72 3 minecraft:air run scoreboard players add #station_layout tlc_lab 1
execute if block 102 70 4 minecraft:smooth_stone if block 102 71 4 minecraft:air if block 102 72 4 minecraft:air run scoreboard players add #station_layout tlc_lab 1
execute if block 102 70 5 minecraft:smooth_stone if block 102 71 5 minecraft:air if block 102 72 5 minecraft:air run scoreboard players add #station_layout tlc_lab 1
execute if block 102 70 6 minecraft:smooth_stone if block 102 71 6 minecraft:air if block 102 72 6 minecraft:air run scoreboard players add #station_layout tlc_lab 1
execute if block 102 70 7 minecraft:smooth_stone if block 102 71 7 minecraft:air if block 102 72 7 minecraft:air run scoreboard players add #station_layout tlc_lab 1
execute if block 98 70 7 minecraft:smooth_stone if block 98 71 7 minecraft:air if block 98 72 7 minecraft:air run scoreboard players add #station_layout tlc_lab 1
execute if block 96 71 5 minecraft:oak_sign[rotation=0] run scoreboard players add #station_layout tlc_lab 1
execute if block 104 71 4 minecraft:oak_sign[rotation=0] run scoreboard players add #station_layout tlc_lab 1
execute if block 94 71 7 minecraft:oak_sign[rotation=0] run scoreboard players add #station_layout tlc_lab 1
execute if block 110 71 7 minecraft:oak_sign[rotation=0] run scoreboard players add #station_layout tlc_lab 1
