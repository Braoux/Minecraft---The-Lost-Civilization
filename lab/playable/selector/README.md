# Sélecteur local TLC — prototype

**Ce n'est pas un hub dans Minecraft.** Les laboratoires livrés utilisent des profils/ports séparés, et leur véritable expérience joueur reste à vérifier. Le sélecteur permet de retrouver le bon paquet et de lancer le bon contrôleur sans recopier une adresse ou confondre Core et Deep Seas/Immersive Aircraft.

1. Télécharger les ZIPs privés déjà remis et les décompresser dans des dossiers distincts. Aucune récupération automatique depuis Internet.
2. Sous Windows, Python 3.12+ (avec Tkinter), ouvrir `Ouvrir-Selecteur.cmd`.
3. Choisir le dossier extrait une fois pour chaque laboratoire souhaité ; inutile de configurer les autres. Le sélecteur vérifie les empreintes des fichiers du paquet exact sans ouvrir les fichiers secrets locaux. Le dossier est mémorisé sur ce PC uniquement.
4. « Pack Prism » copie le chemin du .mrpack correspondant ; l'importer dans une instance Prism séparée (Java 21). « Copier adresse » copie le port local.
5. « Démarrer » ou « Arrêter » ouvre, seulement sur clic, la console du lanceur Python exact déjà fourni. Aucun shell intermédiaire. Les résultats restent dans la console d'origine ; le sélecteur ne déclare jamais le serveur opérationnel ou le véhicule pilotable.
6. Si un dossier est divergent, paquet incomplet, contient fichiers supplémentaires ou liens, le lancement est refusé. Ne jamais effacer les anciens mondes : suivre le guide original ou redécompresser le ZIP officiel dans **un nouveau dossier**.

Docker Desktop Linux Engine est toujours nécessaire pour les laboratoires. Les profils et ports ne changent pas : Create 25576, rail 25577, bateau 25578, véhicule terrestre 25579, train Create 25580, vol civil 25581, train d’équipage 25584 (défi volontaire local, multijoueur entre PC non qualifié). Les profils Core peuvent partager le même .mrpack exact ; ils restent des serveurs distincts. Chaque lanceur garde ses propres règles de sauvegarde/réinitialisation. Ne pas démarrer plusieurs laboratoires sur une machine modeste : arrêter le précédent via sa console.

Aucun compte, mot de passe, pseudo ou contenu de campagne dans le catalogue. Le sélecteur ne télécharge ni ne démarre Docker de lui-même, n'inspecte pas ses conteneurs, ne crée/ne supprime aucune sauvegarde, ne modifie aucun pack, ne prétend pas effectuer un changement d'instance Minecraft automatiquement. Prototype source/offline : interface Windows et essai réel du clic restent à qualifier.
