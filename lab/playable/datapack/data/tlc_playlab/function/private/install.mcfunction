data modify storage tlc_playlab:state installing set value 1b
forceload add -16 -16 15 15
forceload add 80 -16 127 15
schedule function tlc_playlab:private/finish_install 2s replace
