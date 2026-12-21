execute as @a[scores={tlc_recap=1}] run tellraw @s {"text":"Carnet commun. Pour lire les faits déjà partagés : /trigger tlc_recap set 2."}
execute as @a[scores={tlc_recap=2}] run function tlc_recap_fixture:detail
scoreboard players reset @a[scores={tlc_recap=..-1}] tlc_recap
scoreboard players reset @a[scores={tlc_recap=1..}] tlc_recap
scoreboard players enable @a tlc_recap
