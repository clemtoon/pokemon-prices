# vinted-pokemon (désormais : récap enchères GCC Wizards FR + vintage JP)
L'ancien watcher Vinted est dans l'historique git (commit ce36259).
Mail quotidien des enchères **Wizards FR + vintage JP** de gradedcardcenter.com qui expirent bientôt, avec flag 🔥 « bonne affaire »
(prix actuel ≤ 80 % de la médiane des ventes des 180 derniers jours, notes ±1, toutes sociétés de gradation).

Secrets du repo (Settings > Secrets and variables > Actions) :
- `GCC_COOKIE` : en-tête Cookie copié depuis DevTools > Network (requête vers api.gradedcardcenter.com) une fois connecté. Expire : à renouveler. Sans lui, pas de flag.
- `SMTP_USER`, `SMTP_PASS` (mot de passe d'application Gmail), `MAIL_TO`.

Test : onglet Actions > « Récap enchères Wizards FR + vintage JP » > Run workflow. Réglages : `HEURES`, `SEUIL`.
