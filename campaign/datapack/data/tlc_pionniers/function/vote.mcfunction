scoreboard players set @s tlcp_voted 1
scoreboard players add #votes tlcp_world 1
execute if score #votes tlcp_world matches 2.. run scoreboard players set #found tlcp_world 1
