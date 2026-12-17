# scrap-pokemon
Scrapers de bonnes affaires sur les cartes Pokémon gradées. Source actuelle : **gradedcardcenter.com** (`gcc_wizards.py`).
L'ancien watcher Vinted est dans l'historique git (commit `ce36259`).

## GCC : enchères Wizards / vintage
Mail chaque soir à 23h (Paris) des enchères qui finissent bientôt : Wizards 🇫🇷 🇬🇧 🇮🇹 et vintage japonais 🇯🇵 (Original Era).
🇬🇧 et 🇮🇹 n'apparaissent que si 🔥 bonne affaire = prix actuel ≤ 80 % de la médiane des ventes des 180 derniers jours (notes ±1, toutes sociétés).

Secrets du repo (Settings > Secrets and variables > Actions) :
- `GCC_COOKIE` : en-tête Cookie copié depuis DevTools > Network (requête vers api.gradedcardcenter.com) une fois connecté. Expire : à renouveler. Sans lui, pas de flag.
- `SMTP_USER`, `SMTP_PASS` (mot de passe d'application Gmail), `MAIL_TO` (facultatif, défaut `SMTP_USER`).

Test : onglet Actions > « Récap enchères GCC » > Run workflow. Réglages : `HEURES` (déf. 48), `SEUIL` (déf. 0,8).
