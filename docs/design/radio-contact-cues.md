# #507 / #515 — sons originaux de contact radio, sans voix

Le chat vocal de proximité et les talkies doivent rester des activités opt-in. Une pression sur le bouton doit produire un retour tactile bref, puis une vraie voix filtrée lorsque la transmission est effectivement disponible ; le relâchement peut produire une courte queue de squelch. Aucun de ces sons ne doit imiter une transmission fiable lorsque la portée, la fréquence, l'autorisation ou la liaison réelle est inconnue. Ce lot est **artistique seulement**, distinct du modèle DSP synthétique historique et du routage Simple Voice Chat / Simple Radio encore HOLD.

Deux sons non musicaux ont été fabriqués hors Minecraft sous forme de WAV mono PCM 16 bits, 32 kHz, et convertis en Vorbis mono 32 kHz pour une éventuelle ressource de jeu :

| Son | Intention | Durée source | Crête source | RMS source |
|---|---|---:|---:|---:|
| radio_open | Double contact bref et ouverture de squelch | 112 ms | −12,0 dBFS | −30,2 dBFS |
| radio_close | Bruit décroissant et contact de fermeture | 218 ms | −12,0 dBFS | −34,9 dBFS |

Le [générateur d'auteur](../../tools/build-radio-cue-assets.py) fabrique uniquement ces deux signaux bruités, filtrés et enveloppés à partir de graines numériques fixes : aucune voix, musique, enregistrement tiers, signal d'urgence ou tonalité de scénario. Il ne rend pas une voix audible à la radio. Le dossier de sortie doit être neuf, local et contrôlé par son propriétaire ; les WAV ne sont pas écrasés. Les deux fichiers OGG sont des conversions séparées de ces WAV par FFmpeg 7.1.6/libvorbis (qualité 4) lors de la fabrication privée. Les octets de l'encodage peuvent dépendre de l'encodeur ; ne pas assimiler une nouvelle conversion à la version épinglée. Les quatre fichiers sont conservés en privé ; aucun paquet de ressources, code de lecture ou son tiers redistribué.

## Intégration future

- **Émetteur :** retour local facultatif uniquement à son propre action PTT réellement autorisée, distinct du flux transmis. Aucun microphone ouvert par ces fichiers, aucun indicateur à distance de sa pression si le transport n'est pas valide.
- **Récepteur :** cue possible seulement si le propriétaire radio a établi une vraie transition de flux de ce canal pour ce récepteur consentant. Aucune lecture globale, automatisation selon une position, appareil abandonné, pseudo, fréquence secrète ou simple clic. Pas de queue ajoutée à chaque paquet ni de volume multiplié par le nombre de correspondants. Couper la queue si une voix suivante arrive, jamais retarder la communication pour jouer un bruit.
- Volume des cues réglable indépendamment (y compris zéro), pas de tonalité qui masque un signal utile, pas d'effet de gameplay, pas de réutilisation comme preuve de présence, de portée, d'émission, de réception ou d'événement narratif. Les guards d'isolation/audio, authentification, consentement et vrai flux du chantier #507 restent obligatoires ; aucune modification de SVC, Simple Radio ou des profils actuels.
- En l'absence de radio qualifiée, le jeu libre se poursuit sans ce mécanisme et l'intégration demeure désactivée. Ne jamais substituer ces cues à la validation humaine de qualité, du volume, du contexte et de l'accessibilité.

**Preuve :** fabrication et lecture statique des formats et niveaux numériques, deux sons produits, deux encodages Vorbis (durées égales). L'écoute humaine et le mix en jeu ne sont pas évalués ; aucun client, sortie audio, micro, socket, réseau ou test Minecraft lancé. Aucune activation ni choix d'adopter ces assets. Les tickets #507/#515 restent ouverts.
