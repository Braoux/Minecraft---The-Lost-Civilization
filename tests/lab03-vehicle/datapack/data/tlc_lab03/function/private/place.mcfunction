setblock ~1 ~1 ~1 offroad:wheel_mount[facing=west] keep
setblock ~3 ~1 ~1 offroad:wheel_mount[facing=east] keep
setblock ~1 ~1 ~3 offroad:wheel_mount[facing=west] keep
setblock ~3 ~1 ~3 offroad:wheel_mount[facing=east] keep
setblock ~2 ~1 ~3 simulated:white_portable_engine[facing=east,lit=false] keep
setblock ~2 ~1 ~1 minecraft:oak_planks keep
setblock ~2 ~1 ~2 minecraft:oak_planks keep
setblock ~2 ~2 ~2 simulated:physics_assembler[face=floor,facing=north] keep
tellraw @s {"text":"Châssis LAB-03 placé. Poser les pneus et préparer l’assemblage manuellement."}
