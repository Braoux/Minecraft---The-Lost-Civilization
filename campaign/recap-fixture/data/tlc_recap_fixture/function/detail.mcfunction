execute if data storage tlc_recap_fixture:world facts{schema:1b,a:1b} run tellraw @s {"text":"Fait fictif A."}
execute unless data storage tlc_recap_fixture:world facts{schema:1b,a:1b} run tellraw @s {"text":"Aucun fait partagé dans ce carnet."}
