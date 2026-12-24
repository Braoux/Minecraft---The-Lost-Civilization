# #407 — Énergie du dirigeable : chauffe, carburant et coupure native

**Statut : audit bytecode exact et résultats historiques ; aucune nouvelle exécution.** Minecraft 1.21.1 / NeoForge 21.1.268. Objectif : préparer un vrai poste mécanicien en survie, sans moteur créatif, combustible infini, modification des forces, ni changement de configuration globale. La coque propulsée à 710 cellules reste intacte.

## Sources binaires examinées

| Artefact exact | SHA-256 |
|---|---|
| `create-1.21.1-6.0.10.jar` | `ef87fe5709f1ba1f5b8bb20a2925b5afb4669e178fd6d8bf10c167759eefe37a` |
| `create-aeronautics-bundled-1.21.1-1.3.3.jar` | `f430c52eedc1a20f7458c9f5b07cc212fe90869bd302c69c6dedf7b75a2a5c9f` |
| `sable-neoforge-1.21.1-2.0.6.jar` | `9c199157843bf953a47dff625fc5bb41c01a90538d35ad18e6996bbcb8a617c2` |
| Imbriqué `dev.eriksonn.aeronautics.aeronautics-neoforge-1.21.1-1.3.3.jar` | `91a3656860eb7685c4fae635d8afccb64b0b0bdf0e076d50e573627f5714d358` |
| Imbriqué `dev.simulated_team.simulated.simulated-neoforge-1.21.1-1.3.3.jar` | `6a7d67e29029836ee366bd5d7d8a67e2581923975ad00e8fa478cad9dcb624c8` |

Les deux empreintes imbriquées sont recalculées depuis les membres `META-INF/jarjar/` du bundle local exact, puis comparées aux JARs examinés. Inspection `javap -p -c` Java 21 des classes natives, et lecture des recettes embarquées. Pas de nouveau test de comportement, pas de redistribution de binaires.

## 1. Ajustable Burner Aeronautics : chaleur abstraite, pas de combustible consommé

Classes `dev.eriksonn.aeronautics.content.blocks.hot_air.hot_air_burner.HotAirBurnerBlockEntity`, `HotAirBurnerValueBehaviour`, `HotAirBurnerBlock` :

- `updateSignal()` lit le signal voisin natif ; `getGasOutput()` calcule `consigne × signalStrength / 15`. `canOutputGas()` exige signal positif et block entity non retirée. Redstone 0 arrête la production, mais pas instantanément la sustentation déjà accumulée dans l'enveloppe.
- `addBehaviours()` configure `HotAirBurnerValueBehaviour` avec min 5 et maximum de configuration ; `AeroBlockConfigs.hotAirBurnerMaxHotAir` vaut 500 par défaut, portée max 80. La valeur est formatée en m³ logiques. Ce n'est pas une quantité de carburant ni un débit mB de combustible.
- Aucun inventaire, compteur de combustion ou stockage d'énergie dans cette classe. `write/read` conservent notamment signal/état et les données de comportement, pas de consommation de charbon. L'interaction `HotAirBurnerBlock.useItemOn()` convertit la variante du bloc par objet ; elle ne charge aucun carburant.
- Recette native `data/aeronautics/recipe/adjustable_burner.json` : quatre plaques de fer (`c:plates/iron`), deux `create:andesite_alloy`, un redstone (`c:dusts/redstone`), un ingrédient `aeronautics:burner_fire`, dont le tag `data/aeronautics/tags/item/burner_fire.json` contient `minecraft:coal_block`. Le charbon est un coût de fabrication, pas un combustible récurrent dans ce modèle.
- `DefaultLiftingGas.getFillingTime/getEmptyingTime` retournent 180 ; `getLiftStrength()` lit `AeroPhysics.hotAirStrength` stock 1,5. Il faut mesurer la dynamique réelle, pas assimiler 180 à un arrêt instantané.

**Conclusion de design :** ce chauffage est accessible en survie par recette et utile pour la manipulation de sustentation, mais ne constitue pas un système de chauffe à consommation finie. Ne pas annoncer une autonomie thermique mesurable en charbon.

## 2. Simulated Portable Engine : combustible fini, coupure d'alimentation seulement

Classes `dev.simulated_team.simulated.content.blocks.portable_engine.PortableEngineBlockEntity`, `PortableEngineBlock`, `PortableEngineInventory`, `dev.simulated_team.simulated.neoforge.service.NeoForgeSimItemService` :

- `PortableEngineBlockEntity.tick()` côté serveur (offsets 360–506) décrémente `burnTime` d'une unité à chaque tick tant qu'il est positif et non infini, indépendamment de la charge, du clutch et de la valeur RPM. Quand il atteint zéro, le prochain objet combustible du slot est automatiquement consommé. `NeoForgeSimItemService.getBurnTime` utilise `ItemStack.getBurnTime(RecipeType.SMELTING)` ; pas de combustible fabriqué par le test.
- `getGeneratedSpeed()` signe la vitesse par le sens/face, 32 RPM natifs en combustion normale ; superheat multiplie par deux. `PortableEngineInventory` a un slot capacité 64, accepte les objets dont le temps de combustion natif est >0 ; `getCurrentBurnTime()` et `getTotalBurnTime()` permettent le contrôle serveur (total = courant + nombre en slot × temps du prochain combustible). Le comparateur `PortableEngineBlock.analogPower(int)` est une jauge grossière : 0 si vide, sinon `1 + min(total/200,14)` ; saturé 15 dès 2 800 ticks.
- `PortableEngineBlock.useItemOn()` permet l'insertion et la reprise du stock non engagé (main vide sur un slot non vide), sans restituer le combustible déjà brûlé. Aucun arrêt survival natif trouvé dans ce chemin ou `tick()`. Le `setCurrentBurnTime(0)` de l'interaction spéciale relève du `CREATIVE_BLAZE_CAKE` et d'un moteur infini superheated : à exclure, comme toute écriture directe du compteur ou usage du seuil infini `51 840 000`.
- Recette `data/simulated/recipe/red_portable_engine.json` : une plaque fer (`c:plates/iron`), un `simulated:engine_assembly`, un haut-fourneau Minecraft. `data/simulated/recipe/sequenced_assembly/engine_assembly.json` : plaque de fer, 8 boucles Create découpe + presse, résultat d'assemblage moteur pondéré 50 (avec sous-produits natifs). Pas de nouvelle recette/accélération.

**Observé réellement**, banc 710 cellules `tests/airship-fuel-hull407-native` : un charbon ordinaire injecté par le vrai ItemHandler pour chacun des deux moteurs, réserve restante zéro, vitesse moteur −32 RPM, 256 RPM par engrenages, capacité 2 048 SU et stress 1 024 SU en propulsion. 16,6499 blocs en 160 ticks, arrêt stable40 en l'air. Temps de combustion de chaque branche : 1 561 au warm-up, 863 à la fin de la translation, 744 à la fin de l'arrêt. Le combustible diminue donc même à clutch arrêté. Masse réelle de la coque : 234,500. Zéro joueur, pas d'atterrissage ni de chauffe survival indépendante qualifiés.

**Proposition réversible mécanicien :** réserver le charbon dans un baril physique séparé (aucune alimentation automatique continue), préparer et stabiliser d'abord la sustentation, puis charger exactement un charbon par branche via accès natif. Couper les deux clutches pour arrêter la poussée et couper le transfert de nouveau combustible ; le charbon engagé termine sa combustion. Ne pas appeler cela une extinction du moteur ou un arrêt de consommation. Le mécanicien contrôle réserve, jauges, état d'équilibrage et rechargement avant redépart, sans créatif ni opération invisible. Une alimentation symétrique stock avec convoyeur/drainage natif et interlock pourra être éprouvée séparément ; aucune automation de ce type n'est encore qualifiée.

## 3. Piste chauffe survival native : Steam Vent + chaudière Create

Classes `dev.eriksonn.aeronautics.content.blocks.hot_air.steam_vent.SteamVentBlockEntity`, `dev.eriksonn.aeronautics.mixin.steam_vent.BoilerDataMixin`, `SteamLiftingGas`, et Create `com.simibubi.create.content.fluids.tank.BoilerData`, `BoilerData$BoilerFluidHandler` :

- Steam Vent `getAndCacheTank()` cherche un FluidTankBlockEntity **directement dessous** (`CHECKING_DIR=DOWN`). `tick()` lit `controller.boiler.getEngineEfficiency(totalTankSize)`, clamp 0..1. `getGasOutput()` = `consigne × efficacité × signal/15`, `canOutputGas()` exige efficacité positive, signal positif et non-retrait. Type vapeur distinct, mais `SteamLiftingGas` stock strength 1,5, filling/emptying 180 ; config vent max 5 000 et portée 80.
- Le mixin ajoute les vents aux consommateurs de vapeur et à l'activation du boiler (`aeronautics$activeWithVents`, `aeronautics$ventEfficiency`, `aeronautics$countSteamConsumer1`). Ne pas supposer que plusieurs vents ou moteurs ont chacun le débit total de la même chaudière.
- Create `getMaxHeatLevelForBoilerSize(n)=min(18,n/4)` et `getMaxHeatLevelForWaterSupply()=min(18,ceil(waterSupply)/10)` par division entière. Minimum théorique pour niveau 1 : quatre blocs de tank (une colonne 1×1×4 à vérifier nativement), au moins un niveau de chaleur et alimentation d'eau ~10 mB/t indiquée. Rendement actif borné par taille, chaleur et débit, partagé entre consommateurs. `isPassive(int)` exige chaleur passive et bornes taille/eau positives ; le rendement passif de Create est 0,125 avant partage. Ce sont des conditions tirées du code, **pas** un montage déjà qualifié.
- `BoilerFluidHandler.fill` accepte seulement de l'eau, lors d'EXECUTE ajoute l'apport à `gatheredSupply`; `getFluidInTank` est vide, `drain` vide : la chaudière consomme le flux, pas un réservoir d'eau pompable. Pour une autonomie finie il faut une vraie réserve d'eau indépendante et mesurer son drainage. Recette vent : `data/aeronautics/recipe/steam_vent.json`, une plaque d'or (`c:plates/gold`) + un bloc de cuivre. Le `BlazeBurnerBlockEntity` Create fournit les oracles `getActiveFuel/getRemainingBurnTime/isCreative` ; choisir une chauffe réelle noncreative ordinaire.

**Prochain test, en banc stationnaire fermé distinct avant de toucher la coque :**

1. Chaudière candidate 4 tanks, vent directement dessus, Blaze Burner ordinaire et réservoir physique d'eau fini, pompe Create à entraînement fini (pas de source infinie/creative, pas d'injection de force). Deux postes indépendants : chauffe et transfert d'eau. Mesurer la géométrie, l'identité des composants, quantité d'eau initiale, état du combustible et capacité/stress réels. Prévoir un petit réservoir de gaz/enveloppe fermé adapté au banc.
2. Signal 0/5/15 : vérifier sortie nulle à 0, évolution de l'efficacité avec apport d'eau et chauffe, débit natif cohérent, lecture des volumes réellement remplis. Distinguer gas target, remplissage, sustentation, débit de pompe et consommation du stock ; refuser fuite/acteur/stock non prévu. La chauffe consommée et la pompe doivent être mesurées, pas simplement décrites.
3. Couper séparément eau et chauffe, vérifier diminution de l'efficacité puis du volume produit, distinguer délai du boiler et vidange du gaz. Vérifier que l'arrêt de redstone ne recrée aucune ressource. Conserver les quantités avant/après, composants intacts, arrêt propre et aucun chargement permanent.
4. Seulement après PASS stationnaire : dimensionner l'intégration sur la coque (masse/COM réels, capacité ballon 455 cellules historiques, marge de sustentation avec réserve maximale et cabine libre, nouvelle distribution des charges). Pas de crédit de vol issu du banc fixe.

**Fallback si masse/encombrement excessifs :** conserver la coque 710 et le brûleur réglable stock pour les premiers essais, explicitement « sustentation à chaleur abstraite sans consommation thermique », avec propulsion charbon finie et rôle mécanicien réellement utile. Garder la chaudière-vapeur comme option d'engin plus grand / expédition avancée, ou redimensionner une enveloppe et une cabine distinctes après mesure de masse/COM. Ne pas prétendre qu'un plein vapeur à quai garantit un vol durable (vidange native), ni introduire un combustible fictif ou requalifier le brûleur réglable comme survival consommateur. Une future couche de consommation propre à TLC demanderait une conception causale et une qualification distinctes ; pas de substitution pour la preuve stock.
