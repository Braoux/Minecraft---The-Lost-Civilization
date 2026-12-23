# Without an explicit lab install marker this datapack changes nothing.
execute in minecraft:overworld if data storage tlc_playlab:state {installed:1b,version:1} as @a[x=5,y=71,z=0,dx=0,dy=2,dz=0] run function tlc_playlab:enter_station
execute in minecraft:overworld if data storage tlc_playlab:state {installed:1b,version:1} as @a[x=94,y=71,z=8,dx=0,dy=2,dz=0] run function tlc_playlab:return_hub
execute in minecraft:overworld if data storage tlc_playlab:state {installed:1b,version:1} if entity @a[x=110,y=71,z=8,dx=0,dy=2,dz=0] run function tlc_playlab:reset_station
