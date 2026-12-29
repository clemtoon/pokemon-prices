# pokemon-prices
Scrapers de bonnes affaires sur les cartes Pokémon gradées. Source actuelle : **gradedcardcenter.com** (`gcc_wizards.py`).
L'ancien watcher Vinted est dans l'historique git (commit `ce36259`).

## GCC : enchères Wizards / vintage
Mail chaque soir vers 23h (Paris ; GitHub peut démarrer avec plusieurs heures de retard) des enchères qui finissent bientôt : Wizards 🇫🇷 🇬🇧 🇮🇹 et vintage japonais 🇯🇵 (Original Era).
🇬🇧 et 🇮🇹 n'apparaissent que si 🔥 bonne affaire = prix actuel ≤ 80 % de la médiane des ventes des 365 derniers jours (table `gcc_ventes`, même série, numéro, langue et édition) (notes ±1, toutes sociétés).

Secrets du repo (Settings > Secrets and variables > Actions) :
- `SMTP_USER`, `SMTP_PASS` (mot de passe d'application Gmail), `MAIL_TO` (facultatif, défaut `SMTP_USER`).

Test : onglet Actions > « Récap enchères GCC » > Run workflow. Réglages : `HEURES` (déf. 48), `SEUIL` (déf. 0,8).

## eBay (`ebay_pokemon.py`)
Mail chaque soir vers 23h : enchères eBay.fr qui finissent sous 48 h + achats immédiats des dernières 24 h, Wizards FR, lots de communes/peu communes ou rares/holos/éd. 1 à l'unité. Pas de notion de bonne affaire.
Secrets en plus : `EBAY_CLIENT_ID`, `EBAY_CLIENT_SECRET` (clés Production, gratuites : developer.ebay.com > Application Keys).
Les mots-clés (`LOTS`, `UNITES`) et filtres (`EXCLURE`) sont en haut du script.

## Ventes GCC -> Supabase (`gcc_ventes.py`)
Chaque nuit, copie dans la table `gcc_ventes` (projet Supabase `whatstock`) les ventes conclues sur GCC : cartes Wizards FR/EN/JP et Original Era JP.
Le 1er passage charge tout l'historique (depuis mars 2024), les suivants seulement les nouveautés.
Secret en plus : `SUPABASE_KEY` (Supabase > Project Settings > API Keys > Secret key, `sb_secret_...`). Elle ouvre tout le projet : uniquement dans les secrets GitHub.
Test : `python3 test_gcc_ventes.py`.

## Ventes eBay -> Supabase (`ebay_ventes.py`)
Chaque nuit, cherche les enchères eBay.fr de toutes les cartes Wizards FR (`cartes_wizards.json`, noms TCGdex), les suit dans la table privée `ebay_ventes`, puis note le prix final une fois closes.
Pas d'historique avant le premier passage, ni lots, ni achats immédiats, ni promos. `statut = perdue` : eBay ne montrait plus l'annonce, le prix final est inconnu.
Activation (une fois) : exécuter `ebay_ventes.sql` dans Supabase. Mêmes secrets que ci-dessus (`EBAY_*`, `SUPABASE_KEY`).
Prix d'une carte par état ou note : `select * from ebay_prix where carte ilike 'ectoplasma' and serie = 'Fossile';`
Test : `python3 test_ebay_ventes.py`.

## Page de consultation (`docs/index.html`)
https://clemtoon.github.io/pokemon-prices/ : pensée pour le téléphone. Bouton GCC / eBay, recherche (« ectoplasma fossile », « 4/102 »), prix médian d'une carte et détail par note ou état, filtres langue, période, édition, état, société, note, série et prix.
La source eBay demande d'exécuter `ebay_public.sql` une fois : les ventes eBay deviennent alors lisibles par tous.
Activation (une fois) : Settings > Pages > Deploy from a branch > `main` / `/docs`.

## API publique
Documentation interactive : https://clemtoon.github.io/pokemon-prices/api.html (description OpenAPI pour les autres applis : `/openapi.json`).
Lecture seule, JSON, utilisable depuis un navigateur ou un serveur. La clé est publique (la base refuse toute écriture avec elle).

```bash
curl "https://kgxxqzmpqseaukqybikt.supabase.co/rest/v1/gcc_ventes?carte=ilike.*dracaufeu*&societe_gradation=eq.PSA&note=eq.9&order=date_vente.desc&limit=20" \
  -H "apikey: sb_publishable_MCrPiyRtaoLVGOaCpLfQWQ_2EeBnpuU"
```

- Filtres : `colonne=eq.valeur`, `ilike.*texte*`, `gte.` / `lte.` (ex. `montant=gte.50`, `date_vente=gte.2026-01-01`). Colonnes choisies : `select=carte,note,montant`.
- Pagination : `limit` et `offset`, 1 000 lignes maximum par appel. Total : en-tête `Prefer: count=exact`, lu dans `Content-Range`.
- Colonnes : `id, carte, carte_id, serie, extension, langue, annee, edition, rarete, variante, societe_gradation, note, note_details, num_certificat, population, date_vente, fin_enchere, montant, type_vente, nb_offres, item_id, url, image_url, created_at`. `langue` vaut `French`, `English` ou `Japanese` ; `note` est du texte.
- Valeurs possibles des filtres : `/rest/v1/gcc_ventes_filtres` (`champ`, `valeur`, `ventes`).
