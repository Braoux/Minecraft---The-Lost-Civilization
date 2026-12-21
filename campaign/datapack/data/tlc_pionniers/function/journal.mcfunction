tellraw @s {"text":"Les pionniers : le carnet du refuge"}
execute if score #refuge tlcp_world matches 0 run tellraw @s {"text":"Le refuge n’a pas encore été inscrit."}
execute if score #refuge tlcp_world matches 1 run tellraw @s {"text":"Le refuge est inscrit au carnet."}
execute if score #found tlcp_world matches 0 run tellraw @s {"text":"Fouille facultative : deux volontaires peuvent l’ouvrir."}
execute if score #found tlcp_world matches 1 run tellraw @s {"text":"Sous le seuil, une plaque porte le dessin d’une roue. Quelqu’un a vécu ici avant nous."}
