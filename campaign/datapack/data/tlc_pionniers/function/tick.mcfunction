execute if entity @a[scores={tlcp_refuge=1..}] run scoreboard players set #refuge tlcp_world 1
execute as @a[scores={tlcp_fouille=2}] if score #found tlcp_world matches 0 if score @s tlcp_voted matches 1 run function tlc_pionniers:withdraw
execute as @a[scores={tlcp_fouille=1}] if score #refuge tlcp_world matches 1 if score #found tlcp_world matches 0 unless score @s tlcp_voted matches 1 run function tlc_pionniers:vote
execute as @a[scores={tlcp_journal=1..}] run function tlc_pionniers:journal
scoreboard players set @a tlcp_refuge 0
scoreboard players enable @a tlcp_refuge
scoreboard players set @a tlcp_fouille 0
scoreboard players enable @a tlcp_fouille
scoreboard players set @a tlcp_journal 0
scoreboard players enable @a tlcp_journal
