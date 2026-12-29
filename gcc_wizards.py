#!/usr/bin/env python3
"""Enchères Wizards FR sur gradedcardcenter.com -> mail quotidien avec flag 'bonne affaire'.

Bonne affaire = prix actuel <= SEUIL x médiane des dernières ventes de la même carte, notes ±1,
toutes sociétés de gradation confondues, lues dans la table gcc_ventes (voir gcc_ventes.py).
Env : SMTP_USER, SMTP_PASS, MAIL_TO (sans SMTP_USER -> affiche au lieu d'envoyer), HEURES (déf. 48), SEUIL (déf. 0.8)
"""
import json, os, smtplib, statistics, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from zoneinfo import ZoneInfo

import charte_mail as charte

API = "https://api.gradedcardcenter.com"
HEURES, SEUIL = float(os.environ.get("HEURES", 48)), float(os.environ.get("SEUIL", 0.8))
H = {"User-Agent": "Mozilla/5.0"}
TABLE = "https://kgxxqzmpqseaukqybikt.supabase.co/rest/v1/gcc_ventes"
CLE_PUBLIQUE = "sb_publishable_MCrPiyRtaoLVGOaCpLfQWQ_2EeBnpuU"  # lecture seule
now = datetime.now(timezone.utc)
PERIMETRE = {("Wizards", "French"), ("Original Era", "Japanese"), ("Wizards", "English"), ("Wizards", "Italian")}  # Original Era = vintage japonais (1996+)
DRAPEAU = {"French": "🇫🇷", "Japanese": "🇯🇵", "English": "🇬🇧", "Italian": "🇮🇹"}
SEULEMENT_SI_DEAL = {"🇬🇧", "🇮🇹"}  # anglais/italien : dans le mail uniquement si bonne affaire

def get(path, **q):
    url = f"{API}{path}" + ("?" + urllib.parse.urlencode(q) if q else "")
    for essai in range(6):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=25))
            time.sleep(0.3)  # politesse envers l'API
            return r
        except urllib.error.HTTPError as e:
            if e.code != 429 or essai == 5:
                raise
            time.sleep(20 * (essai + 1))  # limite de débit : on patiente

def lots():
    cur = None
    while True:
        d = get("/on-sale-items", limit=50, **({"cursor": cur} if cur else {}))
        yield from d["results"]
        # shortcut: l'API trie par fin d'enchère croissante ; on s'arrête au 1er lot hors horizon (à revoir si le tri change)
        if any(r.get("endTime") and (datetime.fromisoformat(r["endTime"].replace("Z", "+00:00")) - now).total_seconds() > HEURES * 3600 for r in d["results"]):
            return
        cur = d["info"].get("nextCursor")
        if not cur or not d["results"]:
            return

def wanted(r):
    c = r["item"]["collectible"]
    if r["sellingType"] == "FIXED_PRICE" or not r.get("endTime"):
        return False
    h = (datetime.fromisoformat(r["endTime"].replace("Z", "+00:00")) - now).total_seconds() / 3600
    return ((c.get("extension"), c.get("language")) in PERIMETRE and 0 < h <= HEURES)

def ventes(r):
    """Prix des ventes (365 j) de la même carte (série, numéro, langue, édition), notes ±1, toutes sociétés. Source : table gcc_ventes."""
    it, c = r["item"], r["item"]["collectible"]
    ref = (c.get("reference") or "").lstrip("#")
    try:
        note = float((it["grade"] or "x").rstrip("+"))
    except ValueError:
        return []
    if not ref or not c.get("set"):
        return []
    q = dict(select="montant,note", serie=f'eq.{c["set"]}', carte_id=f"eq.{ref}", langue=f'eq.{c["language"]}',
             edition=f'eq.{c["edition"]}' if c.get("edition") else "is.null",  # Edition 1 et Unlimited n'ont pas la même cote
             date_vente=f"gte.{now - timedelta(days=365):%Y-%m-%d}", order="date_vente.desc", limit=1000)
    req = urllib.request.Request(f"{TABLE}?{urllib.parse.urlencode(q)}", headers={"apikey": CLE_PUBLIQUE})
    return comparables(json.load(urllib.request.urlopen(req, timeout=25)), note)

def comparables(lignes, note):
    prix = []
    for v in lignes:
        try:
            if abs(float(v["note"].rstrip("+")) - note) <= 1:
                prix.append(v["montant"])
        except (AttributeError, ValueError):  # notes non chiffrées : "A", "Auth"...
            pass
    return prix

def carte(x):
    haut = f'{x["lang"]} {charte.pastille(x["note"])}'
    if x["deal"]:
        haut += " " + charte.pastille(f'-{round(100 * (1 - x["prix"] / x["med"]))} %', charte.VERT, "#fff")
    ref = f'Médiane <b style="color:{charte.ENCRE}">{x["med"]:.0f} €</b> ({charte.compte(x["n"], "vente")}, notes ±1)' if x["med"] else "Pas assez de ventes comparables"
    return charte.carte(x["url"], x["img"], x["titre"], f'{x["prix"]:.0f} €', haut=haut,
                        details=f'<div style="margin-top:8px">{charte.compte(x["offres"], "offre")} · {ref}</div>', fin=f'Fin {x["fin"]} (dans {x["h"]:.0f} h)')

def page(rows):
    deals = [x for x in rows if x["deal"]]
    return charte.page("Enchères GCC", f'Wizards 🇫🇷 🇬🇧 🇮🇹 et vintage 🇯🇵<br>{charte.compte(len(rows), "enchère")} à moins de {HEURES:.0f} h de la fin · <b style="color:{charte.VERT}">{charte.compte(len(deals), "bonne affaire")}</b>',
                       charte.bloc("🔥 Bonnes affaires", [carte(x) for x in deals]) + charte.bloc("Autres enchères qui se terminent", [carte(x) for x in rows if not x["deal"]]),
                       f"Bonne affaire : prix actuel ≤ {SEUIL * 100:.0f} % de la médiane des ventes des 365 derniers jours. Le prix peut encore monter.<br>")

def main():
    rows = []
    for r in filter(wanted, lots()):
        it, p = r["item"], r["price"]
        try:
            v = ventes(r)
        except urllib.error.HTTPError as e:  # une panne API sur un lot ne doit pas bloquer le mail
            print(f"ventes indisponibles ({e.code}) : {it['title']}")
            v = None
        med = statistics.median(v) if v else None
        rows.append(dict(lang=DRAPEAU[it["collectible"]["language"]], img=f'https://cdn.gradedcardcenter.com/image/width=300,fit=contain,format=jpeg,quality=80/{it["rectoImageKey"]}',
                         fin=(datetime.fromisoformat(r["endTime"].replace("Z", "+00:00")).astimezone(ZoneInfo("Europe/Paris"))).strftime("%d/%m %H:%M"), h=(datetime.fromisoformat(r["endTime"].replace("Z", "+00:00")) - now).total_seconds() / 3600,
                         titre=it["title"], note=f'{it["gradingCompany"]} {it["grade"]}', prix=p, offres=r["bidsNumber"],
                         med=med, n=len(v or []), deal=bool(med and p <= SEUIL * med ),
                         url=f'https://gradedcardcenter.com/item/{r["id"]}'))
    rows = [x for x in rows if x["deal"] or x["lang"] not in SEULEMENT_SI_DEAL]
    rows.sort(key=lambda x: (not x["deal"], x["h"]))
    ligne = lambda x: (f'{"🔥 " if x["deal"] else ""}{x["titre"]} [{x["note"]}] - {x["prix"]:.0f}€ ({x["offres"]} offres)'
                       + (f' - médiane {x["med"]:.0f}€ sur {x["n"]} ventes' if x["med"] else "") + f' - fin dans {x["h"]:.1f}h\n  {x["url"]}')
    texte = f'{len(rows)} enchères Wizards FR/JP/EN/IT finissant sous {HEURES:.0f}h ({sum(x["deal"] for x in rows)} bonnes affaires)\n\n' + "\n".join(map(ligne, rows))
    print(texte)
    if os.environ.get("SMTP_USER"):
        m = EmailMessage(); m["Subject"] = f'GCC Wizards FR/JP/EN/IT : {charte.compte(sum(x["deal"] for x in rows), "bonne affaire")} / {charte.compte(len(rows), "enchère")}'
        m["From"], m["To"] = os.environ["SMTP_USER"], os.environ.get("MAIL_TO") or os.environ["SMTP_USER"]; m.set_content(texte); m.add_alternative(page(rows), subtype="html")
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
            s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASS"]); s.send_message(m)

if __name__ == "__main__":
    main()
