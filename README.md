# pokemon-prices
Scrapers de bonnes affaires sur les cartes Pokémon gradées. Source actuelle : **gradedcardcenter.com** (`gcc_wizards.py`).
Les tests (`test_*.py`) se lancent à chaque push.
L'ancien watcher Vinted est dans l'historique git (commit `ce36259`).

## GCC : enchères Wizards / vintage
Mail chaque soir à 22 h (Paris), déclenché par Supabase (`mails.sql`, jeton GitHub dans le secret Vault `github_actions` ; s'il expire, les mails s'arrêtent), des enchères qui finissent bientôt : Wizards 🇫🇷 🇬🇧 et vintage japonais 🇯🇵 (Original Era).
🇬🇧 n'apparaît que si 🔥 bonne affaire = prix actuel ≤ 80 % de la médiane des ventes des 365 derniers jours (table `gcc_ventes`, même série, numéro, langue, édition et variante) (notes ±1, toutes sociétés).

Secrets du repo (Settings > Secrets and variables > Actions) :
- `SMTP_USER`, `SMTP_PASS` (mot de passe d'application Gmail), `MAIL_TO` (facultatif, défaut `SMTP_USER`).

Test : onglet Actions > « Récap enchères GCC » > Run workflow. Réglages : `HEURES` (déf. 48), `SEUIL` (déf. 0,8).

## eBay (`ebay_pokemon.py`)
Mail chaque soir à 22 h, déclenché de la même façon : enchères eBay.fr qui finissent sous 48 h + achats immédiats des 30 dernières heures (40 annonces affichées par liste), Wizards FR, lots de communes/peu communes ou rares/holos/éd. 1 à l'unité (communes, peu communes et énergies : édition 1 seulement, d'après `courantes.json`, raretés TCGdex), à plus de 15 € (`PRIX_MIN` ; prix actuel pour une enchère, sauf holos et rares à l'unité, gardées à tout prix). Pas de notion de bonne affaire.
Secrets en plus : `EBAY_CLIENT_ID`, `EBAY_CLIENT_SECRET` (clés Production, gratuites : developer.ebay.com > Application Keys).
Les mots-clés (`LOTS`, `UNITES`) et filtres (`EXCLURE`, et ceux communs avec le suivi des ventes) sont en haut du script.

## Ventes GCC -> Supabase (`gcc_ventes.py`)
Chaque nuit, copie dans la table `gcc_ventes` (projet Supabase `whatstock`) les ventes conclues sur GCC : cartes Wizards FR/EN/JP et Original Era JP.
Le 1er passage charge tout l'historique (depuis mars 2024), les suivants seulement les nouveautés.
Secret en plus : `SUPABASE_KEY` (Supabase > Project Settings > API Keys > Secret key, `sb_secret_...`). Elle ouvre tout le projet : uniquement dans les secrets GitHub.
Installation : `gcc_ventes.sql` dans Supabase. Test : `python3 test_gcc_ventes.py`.

## Ventes eBay -> Supabase (`ebay_ventes.py`)
Deux fois par jour, relève les annonces eBay.fr (enchères et achats immédiats) des cartes Wizards FR, sauf communes, peu communes et énergies hors édition 1 (`docs/cartes_wizards.json`, noms TCGdex, lu aussi par la page), puis relit celles qui sont finies ou ont disparu : vendue ou non, prix, état et, si elle est vendue, toutes ses photos (`photos`).
État déduit du titre, puis de la description, puis du champ rempli par le vendeur (`etat_source`). `offre_possible` : le prix payé peut être inférieur à `montant`.
Pas d'historique avant le premier passage (29/12/2026), ni lots, ni achats immédiats sans numéro de carte dans l'annonce (sauf promos Black Star, ajoutées le 30/12/2026).
`statut` : `suivie`, `vendue`, `invendue`, `perdue` (eBay ne la montre plus), `ecartee` (carte non française ou titre refusé par les filtres), `ignoree` (retirée à la main).
Lecture et corrections (⋯ sur une vente) depuis la page, réservées au compte Supabase dont `app_metadata.admin` vaut `true` ; un passage n'écrase jamais une correction. Bilan de chaque passage dans `ebay_passages`.
Installation : `ebay_ventes.sql` dans Supabase, mêmes secrets que ci-dessus (`EBAY_*`, `SUPABASE_KEY`). Test : `python3 test_ebay_ventes.py`.
Quota eBay : 5 000 recherches par jour, environ 1 700 par passage. GitHub coupe les tâches planifiées d'un dépôt public après 60 jours sans activité : le Suivi alerte après 30 h sans passage.

## Page de consultation (`docs/index.html`)
https://clemtoon.github.io/pokemon-prices/ : pensée pour le téléphone, avec une icône et un affichage plein écran une fois ajoutée à l'écran d'accueil (`icone.svg` est la source de `icone.png`). Onglets eBay / GCC, petit bouton Suivi (lignes récupérées par jour), recherche (« ectoplasma fossile », « 4/102 » ; « Quelle carte ? » propose aussi les cartes sans vente ; images TCGdex, sinon la photo d'une vente), annonce ouverte dans la page avec ses photos, prix médian d'une carte et détail par note ou état, état (un ou plusieurs ; Mint compte en NM et TBE en EX, la base garde l'état d'origine) et Édition 1 (sur GCC, réglette de notes de 1 à 10 où une demi-note compte dans les deux notes voisines) en un geste sous la recherche, le reste (langue, période, société, série, prix…) dans « Filtres ».
Bouton Cardmarket sur la fiche d'une carte : page de la carte avec la langue, l'édition et l'état minimum choisis (le moins bon si plusieurs, Good par défaut). Les adresses viennent de `docs/cardmarket.json` (id TCGdex -> chemin, relevé par `resolve.js` du dépôt `prix_wizard`, plus Expedition et Aquapolis) ; carte absente du fichier ou japonaise : recherche par nom. Logo : Simple Icons. Tampon « Edition 1 », `ebay.svg` et `gcc.svg` : images fournies par l'utilisateur, vectorisées.
eBay et Suivi demandent de se connecter (une fois par appareil) ; GCC reste public.
Activation (une fois) : Settings > Pages > Deploy from a branch > `main` / `/docs`.

Apparence de la page, de l'icône et des deux mails (`charte_mail.py`) : charte d'EasyList (`listing-cartes`), sombre de 2 h à 8 h pour la page.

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
