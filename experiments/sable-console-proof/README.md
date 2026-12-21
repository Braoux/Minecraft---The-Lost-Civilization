# Preuve console Sable (fixture #24)

Le vérificateur hors ligne n'ouvre ni n'interroge le serveur. Il ne concerne que le format anglais de Sable 2.0.6.

1. Identifier et marquer physiquement un seul rig d'essai. Garder la même dimension et observer le même rig dans les deux captures. Utiliser une zone dédiée sans second sous-niveau sélectionnable ; confirmer la cible par un identifiant affiché si disponible, sinon par observation et sélection contrôlée. Si le doute persiste, ne pas utiliser la capture. Un déplacement du sélecteur vers un autre rig invalide la paire.
2. Exécuter `/sable info @l` depuis le contexte opérateur qui sélectionne ce rig (dans la console serveur, saisir la commande sans slash si nécessaire et uniquement si le contexte cible est certain). Capturer la sortie complète de chaque invocation. Ne pas choisir une position parmi plusieurs. Ne normaliser que les préfixes de journal et la copie des lignes, sans traduire, arrondir de nouveau ni modifier le compte.
3. Dans chaque fichier UTF-8 d'une seule invocation, ajouter exactement une ligne `Rig: fixture-rig` (nom stable convenu par l'opérateur, pas un identifiant authentifié). Conserver le compte et la position. Exemple fictif :

```text
Rig: fixture-rig
Found 1 sub-levels:
    Position: 20.00 64.00 -5.00
```

```sh
python3 check.py before.txt after.txt --min-horizontal 1.0
python3 -m unittest -v
```

Codes : 0 = seuil horizontal atteint, 1 = mouvement horizontal insuffisant, 2 = entrée ambiguë/invalide. Le mouvement vertical seul ne compte pas. Conserver les captures brutes et normalisées, la dimension, l'identité visuellement confirmée, les conditions et le seuil fixé avant essai. Les positions sont arrondies par Sable au centième ; ne pas surinterpréter un résultat proche du seuil. Cet outil ne vérifie pas les étiquettes, ne mesure pas une trajectoire et ne prouve pas une cause motrice : il faut une capture témoin sans alimentation dans des conditions comparables avant toute attribution.
