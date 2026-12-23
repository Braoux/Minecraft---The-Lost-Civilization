execute unless data storage tlc_playlab:state {installing:1b} unless data storage tlc_playlab:state {installed:1b,version:1} run return 0
# Synthetic platform, not the campaign. Absolute coordinates are lab-local.
fill -10 70 -10 10 70 10 minecraft:smooth_stone
fill -10 71 -10 10 71 -10 minecraft:oak_fence
fill -10 71 10 10 71 10 minecraft:oak_fence
fill -10 71 -10 -10 71 10 minecraft:oak_fence
fill 10 71 -10 10 71 10 minecraft:oak_fence
setblock 5 70 0 minecraft:gold_block
setblock 5 71 -1 minecraft:oak_sign[rotation=0]{front_text:{messages:['{"text":"ATELIER CREATE"}','{"text":"Transmission"}','{"text":"Marche sur or"}','{"text":"pour entrer"}']}}
setblock 0 71 -3 minecraft:oak_sign[rotation=0]{front_text:{messages:['{"text":"TLC LAB v1"}','{"text":"Sans campagne"}','{"text":"Stations prêtes"}','{"text":"selon catalogue"}']}}
