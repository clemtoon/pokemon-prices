# vinted-pokemon
Alerte mail pour les nouvelles annonces Vinted.fr de cartes Pokémon vintage FR. Tourne toutes les ~10 min via GitHub Actions.

Secrets du repo (Settings > Secrets > Actions) : `SMTP_USER` (adresse Gmail), `SMTP_PASS` ([mot de passe d'application](https://myaccount.google.com/apppasswords)), `MAIL_TO` (optionnel).
Lancer le workflow une 1ère fois à la main (Actions > watch > Run) : il mémorise l'existant sans envoyer de mail.
Recherches et filtres : en haut de `vinted_watch.py`.
