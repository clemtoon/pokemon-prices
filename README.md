# vinted-pokemon
Alerte mail pour les nouvelles annonces Vinted.fr de cartes Pokémon vintage FR. Tourne en boucle sur un vieux téléphone Android avec Termux
(GitHub Actions est bloqué par Vinted : 403).

## Installation sur le Pixel
1. Installe **Termux** depuis F-Droid (pas le Play Store, version obsolète). Installe aussi **Termux:Boot** (F-Droid) pour le démarrage auto.
2. Dans Termux :
   ```
   pkg install -y python git
   pip install requests
   git clone https://github.com/clemtoon/vinted-pokemon && cd vinted-pokemon
   cat > ~/.vinted_env <<EOF
   SMTP_USER=ton.adresse@gmail.com
   SMTP_PASS=motdepasseapplication16car
   MAIL_TO=ton.adresse@gmail.com
   EOF
   ./run.sh
   ```
   (repo privé : `git clone` demandera ton identifiant GitHub + un token ; ou rends le repo public, il ne contient aucun secret.)
3. Réglages Android : Paramètres > Applis > Termux > Batterie > **Non restreint**, et laisse le téléphone branché.
4. Démarrage auto : `mkdir -p ~/.termux/boot && printf '#!/data/data/com.termux/files/usr/bin/bash\ncd ~/vinted-pokemon && ./run.sh\n' > ~/.termux/boot/vinted && chmod +x ~/.termux/boot/vinted`

La 1ère passe mémorise les annonces existantes sans envoyer de mail. Recherches et filtres : en haut de `vinted_watch.py`.
