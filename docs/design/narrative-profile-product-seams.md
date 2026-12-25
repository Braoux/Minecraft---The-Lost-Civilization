# #121 — Préférences narratives, raccord produit sans questionnaire

**Conception, pas intégration.** Ce document complète le [moteur générique](../../runtime/expedition-core/NARRATIVE-PROFILE.md), sans changer l’ouverture historique ni l’alpha remise. La proposition d’auteur distincte de survie libre est une option de composition, pas une preuve d'ouverture. Le lot privé a été choisi et relu au périmètre auteur pour cette option uniquement ; l'origine exacte de #75 reste à retrouver. Aucune correspondance à ses lieux, objets, choix ou progressions n'est affirmée.

## Inventaire des six frontières

| Système | Acquis dans le dépôt | Raccord futur, refus par défaut |
| --- | --- | --- |
| Prologue | [Continuité de première session](first-session-continuity-author-v01.md) ; [état des sources](campaign-source-recovery-status.md). Préserver le candidat historique ; possibilités facultatives d'auteur. | Un contexte personnel ne peut être proposé qu'à l'occasion d'une activité réellement disponible, sans retarder la survie. Pas de greffe automatique au parcours #75. |
| Événements | [Director](../../runtime/expedition-core/DIRECTOR-RHYTHM.md) et [réarmement explicite](../../runtime/expedition-core/CAMPAIGN-EVENT-REARM.md), modèles hors jeu. | Le profil n'est ni autorité ni preuve d'effet ; pas de stimulus négatif à cause d'un refus ou de l'absence. Une proposition du Director peut être déclinée. |
| Carnet | [Raccord](../../runtime/expedition-core/EXPEDITION-NOTEBOOK-INTEGRATION.md) et [persistance](../../runtime/expedition-core/EXPEDITION-NOTEBOOK-PERSISTENCE.md), options inactives. | Notes, photos, cartes, partages volontaires et consentement à leur audience ne sont jamais des observations de profil. Aucune copie de contenu ou de scores dans le carnet commun. |
| Session / équipage | [Rôles](../../runtime/expedition-core/CREW-VOYAGE-ROLES.md) et [checkpoint de voyage](../../runtime/expedition-core/CREW-VOYAGE-CHECKPOINT.md), quatre fonctions distinctes. | Poste choisi et réassignable indépendamment de la personnalité. Deux personnes ont le droit aux mêmes préférences ; le nombre de postes authentiques pour un voyage reste une exigence séparée. |
| Progression | [Admission de faits](../../runtime/expedition-core/CAMPAIGN-FACT-ADMISSION.md), [faits de campagne](../../runtime/expedition-core/CAMPAIGN-FACTS.md). | Un choix personnel ne déverrouille ni fact, ni technologie, ni lieu, ni récompense. L'absence de profil ne change pas la progression collective. |
| Persistance | [Snapshot de campagne](../../runtime/expedition-core/CAMPAIGN-SNAPSHOT-STORE.md) et checkpoint privé du modèle #849. Source candidate, sans propriétaire durable de profil activé. | Adaptateur authentifié distinct, consentement et époque actuels, admission personnelle autorisée, CAS exact confirmé avant restitution ; retrait prioritaire, aucune exposition d’un ancien résultat en cas d’incertitude. |

## Expérience et grille synthétique

Conserver la vie libre : construire, explorer, travailler ou passer son tour. Ne pas présenter ces activités comme un examen, mais ne jamais en faire une collecte cachée. Un accord compréhensible et distinct pour l'usage de préférences personnelles est requis avant toute observation ; il ne signifie pas que le joueur a consenti à un partage, une révélation, un classement ou un rôle. Le consentement à recevoir une aide ponctuelle reste séparé. Le joueur peut l'arrêter sans perdre de progression. Sans accord, les mêmes activités restent disponibles sans capture.

Le catalogue synthétique du modèle comporte 10 axes, 16 archétypes et 8 contextes abstraits, avec contraintes de preuve et bornes documentées. La grille ci-dessous définit uniquement des situations fictives de validation produit, pas des énigmes, des scènes à placer ou une interprétation psychologique du joueur.

| Situation fictive | Intention d'interface | Effet de profil admissible | Ce qui reste identique |
| --- | --- | --- | --- |
| Le joueur choisit de demander une aide précise | Proposer une assistance pour cette tâche, si elle existe | Aucun par défaut ; au plus une préférence déclarée personnellement, dans un contexte catalogué et après accord spécifique | Ressources, lieu, progression et accès aux autres postes |
| Le joueur choisit une manière de consulter une information | Offrir plusieurs formes de consultation également accessibles | Même règle ; aucune analyse implicite de lecture, du temps ou du chemin choisi | Information essentielle identique, quel que soit le choix |
| Le joueur préfère passer, refuse, ou est absent | Aucun rappel punitif ; possibilité de revenir plus tard | Aucune preuve, aucune pénalité | Toutes les prochaines activités restent ouvertes |
| Deux joueurs déclarent des choix identiques | Permettre l'entraide sans imposer de répartition | Chaque observation reste individuelle ; aucun quota de classe | Les rôles techniques restent sélectionnables librement |
| Deux occasions authentiques distinctes, accordées, dans la durée | Ouvrir éventuellement une adaptation de présentation explicitement choisie | Le modèle peut rester indéterminé ou synthétiser des préférences ; aucune étiquette aux autres joueurs | Aucun bonus, filtre d'accès, influence sur les mystères ou exigence de présence |
| Retrait ou accord obsolète pendant une reprise | Retirer les préférences et revenir au neutre | Refuser l'ancienne époque ; ne pas exposer un résultat incertain ; réconciliation côté propriétaire | L'aide manuelle, le carnet et la progression commune ne sont pas supprimés |

Les exemples de ce tableau ne sont pas le catalogue de scènes. Pour le moteur, les séquences contrastées et hybrides sont déjà couvertes par [les fixtures synthétiques](../../runtime/expedition-core/model-tests/NarrativeProfileTest.java) et son critère MVP modèle ; pas de nouvelle qualification revendiquée.

## Sélection auteur, adoption et limites

Un micro-lot d'alternatives ordinaires a été retenu dans un dossier privé et relu indépendamment : trois alternatives, dont zéro ou une seule au premier soir, aucune capture implicite, aucun score ou profil inféré, pas de répartition forcée. Ce sont des options de composition préservant la liberté, pas des scènes d'évaluation mises en jeu. Les trois alternatives ne doivent pas être préchargées comme un parcours obligatoire. Le montage privé et ses références originales restent hors dépôt public.

Avant une future intégration au prologue : retrouver ou associer exactement la source de l'ouverture historique, confirmer quelle variante est retenue, vérifier la disponibilité et le retour, définir l'interface d'accord et de retrait authentifiée, puis seulement relier les éventuelles préférences explicites à des contextes catalogués réels. Aucun consentement n'est déduit des gestes ordinaires. L'absence de collecte est le défaut sûr ; tout autre état est un choix réversible et personnel. L'autorité, la persistance, la naturalité du prologue et l'expérience coopérative restent à qualifier. Aucune activation, scène nouvelle sur la sauvegarde, test ou sollicitation de session joueur.
