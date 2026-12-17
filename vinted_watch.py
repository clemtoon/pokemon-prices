#!/usr/bin/env python3
"""Une passe : cherche les nouvelles annonces Vinted.fr (cartes Pokémon vintage FR) et les envoie par mail.
Env : SMTP_USER, SMTP_PASS (mot de passe d'application Gmail), MAIL_TO (défaut = SMTP_USER). Sans SMTP_USER : affichage seul."""
import json, os, smtplib, requests
from email.message import EmailMessage

QUERIES = ["carte pokemon wizards", "carte pokemon base set français", "carte pokemon holo edition 1",
           "lot cartes pokemon vintage", "carte pokemon 1999", "carte pokemon fossile jungle"]
MAX_PRICE = None                       # ex: 200 (euros)
# shortcut: filtre FR = mots-clés sur le titre; Vinted n'a pas de filtre langue, à affiner selon tes faux positifs
EXCLUDE = ["english", "anglais", "japonais", "japanese", "jap ", "korean", "coréen", "allemand", "german", "proxy", "custom", "repro"]
SEEN_FILE = "seen.json"
BASE = "https://www.vinted.fr"

s = requests.Session()
s.headers["User-Agent"] = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"

def search(q):
    p = {"search_text": q, "order": "newest_first", "per_page": 30}
    if MAX_PRICE: p["price_to"] = MAX_PRICE
    for _ in range(2):  # 1er essai sans cookie valide -> 401, on récupère la session et on réessaie
        r = s.get(f"{BASE}/api/v2/catalog/items", params=p, timeout=15)
        if r.status_code != 401:
            r.raise_for_status()
            if "json" not in r.headers.get("content-type", ""):
                raise RuntimeError("réponse non-JSON : anti-bot Vinted (essaie depuis ta connexion perso)")
            return r.json()["items"]
        s.get(BASE, timeout=15)
    raise RuntimeError("401 persistant : Vinted bloque (cookie/anti-bot)")


def mail(items):
    lines = [f'{it["title"]} - {it["price"]["amount"] if isinstance(it["price"], dict) else it["price"]}€\n{it["url"]}' for it in items]
    print("\n\n".join(lines), flush=True)
    u = os.environ.get("SMTP_USER")
    if not u: return
    m = EmailMessage()
    m["Subject"], m["From"], m["To"] = f"Vinted : {len(items)} nouvelle(s) carte(s) Pokémon", u, os.environ.get("MAIL_TO", u)
    m.set_content("\n\n".join(lines))
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as srv:
        srv.login(u, os.environ["SMTP_PASS"]); srv.send_message(m)

seen = set(json.load(open(SEEN_FILE))) if os.path.exists(SEEN_FILE) else None
new = {}
ok = False
for q in QUERIES:
    try:
        for it in search(q):
            ok = True
            if not any(w in it["title"].lower() for w in EXCLUDE):
                new[it["id"]] = it
    except Exception as e:
        print("erreur:", q, e)
if not ok: raise SystemExit("aucune recherche n'a abouti (anti-bot ?)")
if seen is not None and (fresh := [it for i, it in new.items() if i not in seen]):
    mail(fresh)
# 1ère passe : on mémorise sans envoyer
json.dump(sorted((seen or set()) | set(new)), open(SEEN_FILE, "w"))
