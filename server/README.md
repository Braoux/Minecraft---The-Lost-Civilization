# Laboratoire — bootstrap non testé

Ne pas utiliser pour le monde définitif. Le Compose est un squelette, pas une distribution du modpack. Aucun démarrage effectué.

1. Installer Docker et Compose.
2. Copier .env.example vers .env.
3. Renseigner une image itzg/minecraft-server Java 21 épinglée et une version NeoForge publiée compatible 1.21.1 après qualification.
4. Lire et accepter personnellement https://www.minecraft.net/eula avant EULA=TRUE.
5. Renseigner les pseudonymes autorisés.
6. Exécuter docker compose config --quiet puis docker compose up -d et docker compose logs -f.
7. Vérifier la connexion locale avec le client de même version. Le port est limité à localhost ; l'accès distant sera traité séparément.
8. Arrêter avec docker compose stop. Ne pas utiliser down -v sauf destruction volontaire du laboratoire.

Les mods ne sont pas encore installés. Aucun accès public ni service payant.
