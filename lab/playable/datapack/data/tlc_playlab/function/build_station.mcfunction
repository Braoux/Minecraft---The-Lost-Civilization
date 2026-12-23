execute unless data storage tlc_playlab:state {installing:1b} unless data storage tlc_playlab:state {installed:1b,version:1} run return 0
# Reset only this disposable station's bounded volume.
fill 90 71 -12 114 78 12 minecraft:air
fill 90 70 -12 114 70 12 minecraft:smooth_stone
fill 90 71 -12 114 71 -12 minecraft:oak_fence
fill 90 71 12 114 71 12 minecraft:oak_fence
fill 90 71 -12 90 71 12 minecraft:oak_fence
fill 114 71 -12 114 71 12 minecraft:oak_fence
# Small wheel faces east: X axle. Water flows north-to-south directly below hub.
fill 99 71 -4 99 71 4 minecraft:glass
fill 101 71 -4 101 71 4 minecraft:glass
setblock 100 71 -5 minecraft:glass
setblock 100 71 4 minecraft:glass
setblock 100 72 0 create:water_wheel[facing=east]
setblock 101 72 0 create:shaft[axis=x]
setblock 102 72 0 create:clutch[axis=x,powered=false]
setblock 103 72 0 create:cogwheel[axis=x]
setblock 104 72 0 create:shaft[axis=x]
setblock 105 72 0 create:cogwheel[axis=x]
setblock 102 72 1 minecraft:smooth_stone
setblock 102 73 1 minecraft:lever[face=floor,facing=north,powered=false]
setblock 100 71 -4 minecraft:water[level=0]
# Sign/front faces positive Z; the play side is south of the rig.
setblock 96 71 5 minecraft:oak_sign[rotation=0]{front_text:{messages:['{"text":"TRANSMISSION"}','{"text":"Observe la roue"}','{"text":"Actionne le"}','{"text":"levier deux fois"}']}}
setblock 104 71 4 minecraft:oak_sign[rotation=0]{front_text:{messages:['{"text":"Roue en amont"}','{"text":"Toujours active"}','{"text":"Sortie stop puis"}','{"text":"redémarre"}']}}
# Two pads, safely outside the build and water.
setblock 94 70 8 minecraft:gold_block
setblock 94 71 7 minecraft:oak_sign[rotation=0]{front_text:{messages:['{"text":"HUB"}','{"text":"Marche sur or"}','{"text":"pour revenir"}','{"text":""}']}}
setblock 110 70 8 minecraft:redstone_block
setblock 110 71 7 minecraft:oak_sign[rotation=0]{front_text:{messages:['{"text":"RESET ATELIER"}','{"text":"Marche sur rouge"}','{"text":"Remet en état"}','{"text":"cette station"}']}}
