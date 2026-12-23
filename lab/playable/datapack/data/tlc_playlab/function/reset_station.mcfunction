execute unless data storage tlc_playlab:state {installed:1b,version:1} run return 0
tag @a[tag=tlc_playlab_reset_return] remove tlc_playlab_reset_return
tag @a[x=90,y=69,z=-12,dx=24,dy=12,dz=24] add tlc_playlab_reset_return
tp @a[tag=tlc_playlab_reset_return] 0.5 71 0.5 180 0
function tlc_playlab:build_station
tp @a[tag=tlc_playlab_reset_return] 96.5 71 8.5 180 0
tag @a[tag=tlc_playlab_reset_return] remove tlc_playlab_reset_return
