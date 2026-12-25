# #515 — ambiance musicale originale du retour au foyer

Un premier **motif d'ambiance musicale original**, discret et sans élément narratif, propose de laisser respirer le monde quand les joueurs rentrent préparer la prochaine sortie, bricolent ou conversent. Ce n'est pas une musique associée à une révélation, une énigme, une région ou un événement canonique. Il s'agit d'une ressource d'auteur candidate, non d'une décision d'adoption du son en jeu.

La composition est une boucle de 32 secondes, générée par [le script auteur](../../tools/build-home-ambient-loop.py), sans sample, œuvre empruntée, voix, bibliothèque sonore, enregistrement ou référence musicale reconnaissable. Le lit harmonique évolue par 4 voicings à enveloppes lentes, un second stem ajoute seulement dix notes d'un instrument modal pincé et feutré. L'écriture et la synthèse sont originales, à base de sinus, enveloppes, résonances et délais circulaires calculés. Le motif reste suffisamment rare pour ne pas imposer une musique continue au joueur. Les deux stems sont une possibilité créative, pas une mécanique adaptative qualifiée.

## Matériel fabriqué hors jeu

Les deux stems synchrones et leur mélange d'audition sont effectivement générés, en WAV stéréo PCM16 32 kHz puis en OGG Vorbis stéréo 32 kHz. Une première version plus silencieuse reste une variante non retenue pour le dossier ; la version d'auteur suivante garde un même gain entre les deux stems, plafonné pour le mix. Les mesures de la version conservée :

| Fichier | Durée | Crête WAV | RMS WAV |
|---|---:|---:|---:|
| Lit harmonique | 32 s | −16,6 dBFS | −30,0 dBFS |
| Accents facultatifs | 32 s | −16,6 dBFS | −36,5 dBFS |
| Mix d'audition | 32 s | −13,0 dBFS | −29,2 dBFS |

1 024 000 échantillons par canal et fichier ; les trois durées OGG sont également de 32 secondes. La lecture numérique du WAV constate un écart de niveau très faible entre le dernier et le premier échantillon (au plus environ 0,00013 pleine échelle). Cela ne constitue **pas** une validation auditive de la boucle, du timbre, de la compression Vorbis ou de la transition dans Minecraft. Les sons restent non écoutés par un humain et leur qualité musicale n'est pas qualifiée.

Le générateur emploie Python/NumPy 2.3.5 dans un dossier de sortie neuf ; conversion distincte FFmpeg 7.1.6/libvorbis qualité 4. Les OGG exacts de la fabrication privée sont conservés sans les ajouter au dépôt. Le WAV et son encodage peuvent dépendre de l'environnement de calcul et de l'encodeur : ne pas assimiler de nouveaux octets à ceux relus. Aucune ressource tierce n'est fournie.

## Proposition d'usage, pas de routage actif

- Une ambiance peut accompagner un retour librement vécu sans révéler un événement, et rester absente si le joueur souhaite le silence. Le foyer construit par les joueurs n'est pas identifié ou suivi automatiquement.
- Une future intégration pourrait employer le seul lit musical ou ajouter les accents à un moment volontaire et approprié, avec fondu et volume propre. Ne pas déclencher un stem à chaque clic, action, mesure, présence ou accès ; ne pas recouvrir une communication radio, un avertissement, un indice acoustique ou la musique Vanilla.
- Aucun déclencheur spatial ou narratif n'est précisé, aucune condition de scène, écoute distante, synchronisation multijoueur, permission, stockage durable ou moteur audio ajouté. Les deux ressources peuvent rester entièrement non utilisées. Les profils #361/#507 sont indépendants.
- La vraie écoute, la transition et le niveau dans le mix devront être appréciés en jeu lorsque les essais seront repris ; les paramètres actuels ne garantissent pas le confort ou les performances des PC.

**Preuve :** fabrication d'auteur réelle et valeurs numériques du fichier, pas de capture de jeu ni de validation humaine sonore. Aucun client, serveur, microphone, flux de voix, téléchargement d'œuvre, lecture native, test Minecraft, paquet de ressources, adoption ou modification de sauvegarde.

## Incrément de produit ultérieur — écoute volontaire au foyer

Une [paire de packs d’auteur](hearth-audio-pair.md) a été fabriquée à partir du mix original réduit en mono, avec une recette de pastille sonore, un véritable format candidat de chanson de jukebox et le son original dans des ressources dédiées. Elle reste non installée et sans écoute humaine ou native vérifiée. Aucune musique automatique, ressource Vanilla remplacée ou nouvelle progression.
