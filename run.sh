#!/data/data/com.termux/files/usr/bin/bash
# Boucle : une passe toutes les 2 min. Identifiants dans ~/.vinted_env (voir README).
cd "$(dirname "$0")"
set -a; . ~/.vinted_env; set +a
termux-wake-lock 2>/dev/null
while true; do python vinted_watch.py; sleep 120; done
