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

## eBay (`ebay_pokemon.py`)
Mail chaque soir à 23h : enchères eBay.fr qui finissent sous 48 h + achats immédiats des dernières 24 h, Wizards FR, lots de communes/peu communes ou rares/holos/éd. 1 à l'unité. Pas de notion de bonne affaire.
Secrets en plus : `EBAY_CLIENT_ID`, `EBAY_CLIENT_SECRET` (clés Production, gratuites : developer.ebay.com > Application Keys).
Les mots-clés (`LOTS`, `UNITES`) et filtres (`EXCLURE`) sont en haut du script.

## Ventes GCC -> Supabase (`gcc_ventes.py`)
Chaque nuit, copie dans la table `gcc_ventes` (projet Supabase `whatstock`) les ventes conclues sur GCC : cartes Wizards FR/EN/JP et Original Era JP.
Le 1er passage charge tout l'historique (depuis mars 2024), les suivants seulement les nouveautés. Pas besoin de `GCC_COOKIE`.
Secret en plus : `SUPABASE_KEY` (Supabase > Project Settings > API Keys > Secret key, `sb_secret_...`). Elle ouvre tout le projet : uniquement dans les secrets GitHub.
Test : `python3 test_gcc_ventes.py`.
