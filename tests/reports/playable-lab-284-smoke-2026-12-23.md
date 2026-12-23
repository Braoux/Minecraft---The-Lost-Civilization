# #284 — Premier smoke du laboratoire jouable (23 décembre 2026)

[Run 51290137904](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51290137904), job 158438965290 failure, source exacte 0293db757f46b92a671760978d590518b0dee402, commit one-shot 7192ccff6b8f5218f5830084cfaf2db3a5ad2acf. Toutes les 19 empreintes sources sont confirmées. Marqueurs : `PLAYLAB_CONFIG_PASS`, `PLAYLAB_UP_PASS mode=smoke`, six minutes d'attente, `PLAYLAB_REFUSED stage=smoke_ready`, `PLAYLAB_STOP_PASS`, code 2.

**Blocage constaté :** configuration Compose vérifiée et démarrage du conteneur demandé, mais le serveur n'est pas devenu joignable par le contrôle interne RCON dans le délai. L'arrêt sûr est confirmé, le volume n'est pas supprimé. Ni l'accès runtime, ni les mods installés, ni le hub, ni la transmission, ni le reset n'ont été qualifiés. Aucun port publié, aucun pseudo, aucun joueur, aucun alpha ni contenu de campagne. Ne pas solliciter de test humain.

L'échec peut correspondre à un problème d'installation, d'image, de montages, de configuration ou de réponse RCON. Les logs bruts n'ont pas été publiés ; aucune cause n'est démontrée à ce stade. Ne pas réarmer cette branche. Préparer un diagnostic borné de l'état Docker et des catégories d'erreurs autorisées, isoler la première cause de refus, puis revoir l'incrément sans affaiblir whitelist, isolation, versions ou nettoyage.

La fixture et les contrôles de préparation existent ; le catalogue maintient la station `create-transmission-v1` **expérimentale**. #284/#282 restent ouverts. Les autres stations poursuivent leur préparation séparément.
