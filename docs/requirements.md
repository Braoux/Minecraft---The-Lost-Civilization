# Cahier des charges fonctionnel v0.1.0

Statut : proposition de travail sous mandat délégué. Constitution v0.1.0 validée par le responsable le 21/12/2026. Toutes les exigences restent non testées.

## Communauté

Articles de référence : 6–13.

| ID | Exigence | Critère d’acceptation |
|---|---|---|
| REQ-001 | Monde persistant | Retrouver constructions et inventaires après redémarrage. |
| REQ-002 | Quêtes collectives | Un joueur absent retrouve les objectifs communs accomplis. |
| REQ-003 | Événements majeurs | Déclenchement collectif volontaire, sans bloquer les activités libres. |
| REQ-004 | Journal partagé | Un joueur revenant peut consulter les découvertes. |
| REQ-005 | Protection | Tester accès non autorisés aux biens et animaux. |

## Ingénierie

Articles de référence : 14–19.

| ID | Exigence | Critère d’acceptation |
|---|---|---|
| REQ-006 | Automatisation | Produire et transporter des ressources avec une chaîne mécanique. |
| REQ-007 | Rail | Construire un train et transporter deux joueurs. |
| REQ-008 | Ascenseurs | Transport vertical fonctionnel. |
| REQ-009 | Véhicules terrestres | Construire et piloter un véhicule en blocs. |
| REQ-010 | Aéronefs | Construire un aéronef pilotable avec passager. |
| REQ-011 | Navigation | Construire un bateau pilotable. |
| REQ-012 | Sous-marins | Immerger, naviguer et refaire surface avec deux joueurs. |
| REQ-013 | Bases mobiles | Tester stockage et interactions à bord. |
| REQ-014 | Transport simple | Un novice peut utiliser un véhicule sans ingénierie avancée. |
| REQ-015 | Persistance physique | Déconnexion, changement de chunks et redémarrage sans perte. |

## Vie quotidienne

Articles de référence : 20–23.

| ID | Exigence | Critère d’acceptation |
|---|---|---|
| REQ-016 | Animaux | Adopter chien et chat et vérifier persistance. |
| REQ-017 | Agriculture et élevage | Produire des aliments sans technologie avancée. |
| REQ-018 | Cuisine | Préparer des recettes variées. |
| REQ-019 | Décoration | Aménager une habitation avec mobilier. |
| REQ-020 | Artisanat et échanges | Partager et échanger des ressources librement. |
| REQ-021 | Absence | Aucune pénalité artificielle liée à une absence. |

## Campagne

Articles de référence : 24–29.

| ID | Exigence | Critère d’acceptation |
|---|---|---|
| REQ-022 | Lore | Six chapitres cohérents sur la civilisation disparue. |
| REQ-023 | Quêtes | Environ 50 quêtes principales en français. |
| REQ-024 | Liberté | Fabriquer un véhicule avant son chapitre sans verrouillage. |
| REQ-025 | Exploration | Découvertes terrestres, maritimes, abyssales et aériennes. |
| REQ-026 | Dialogues | Présenter indices et personnages sans répétition obligatoire. |
| REQ-027 | Fin de campagne | Accéder à l’End et continuer la survie ensuite. |
| REQ-028 | Récompenses | Pas de pay-to-win ni farming artificiel. |

## Graphismes et qualité

Articles de référence : 30–42.

| ID | Exigence | Critère d’acceptation |
|---|---|---|
| REQ-029 | Profils | Trois profils locaux sans différence fonctionnelle. |
| REQ-030 | Eau | Reflets et transparence sur profil économique, à qualifier. |
| REQ-031 | Immersion | Éclairage, paysages, sons et animations cohérents. |
| REQ-032 | Performance client | 60 FPS moyens et 1% low >=40 sur scène reproductible 1080p. |
| REQ-033 | Performance serveur | 20 TPS et MSPT p95 <50 ms à quatre joueurs en charge représentative. |
| REQ-034 | Stabilité | Quatre heures sans crash ni corruption. |
| REQ-035 | Versions | Manifeste exact et empreintes des fichiers. |
| REQ-036 | Licences | Source officielle et droits documentés pour chaque dépendance. |
| REQ-037 | Qualification | Chaque résultat porte environnement, version, date et preuve. |
| REQ-038 | Génération | Figer la génération avant monde officiel. |

## Exploitation

Articles de référence : 43–47.

| ID | Exigence | Critère d’acceptation |
|---|---|---|
| REQ-039 | Docker | Déployer serveur dédié avec Compose et volume persistant. |
| REQ-040 | Installation | Importer le pack sur un launcher compatible et se connecter. |
| REQ-041 | Sécurité | Authentification officielle, whitelist, secrets hors Git. |
| REQ-042 | Sauvegarde | Sauvegarde automatisée séparée du monde actif. |
| REQ-043 | Restauration | Restaurer une copie et vérifier inventaires, structures et quêtes. |
| REQ-044 | Migration | Déplacer le monde et la configuration vers un autre hôte. |
| REQ-045 | Mise à jour | Tester sur copie, documenter retour arrière. |

## Priorités
Le laboratoire physique et la performance minimale précèdent la campagne complète. Les extensions graphiques et mods secondaires sont réversibles ; aucune réduction d’un pilier constitutionnel sans arbitrage. Aucun service payant.
