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
    pct = f'-{round(100 * (1 - x["prix"] / x["med"]))} %' if x["med"] and x["prix"] < x["med"] else ""
    couleur = "#16a34a" if x["deal"] else "#6b7280"
    ref = (f'<div style="font-size:13px;color:#374151">Médiane des ventes : <b>{x["med"]:.0f} €</b> <span style="color:#6b7280">({x["n"]} ventes, notes ±1)</span></div>'
           if x["med"] else '<div style="font-size:13px;color:#9ca3af">Pas assez de ventes comparables</div>')
    return f'''<table width="100%" cellpadding="0" cellspacing="0" style="border:2px solid {couleur if x["deal"] else "#e5e7eb"};border-radius:12px;margin:0 0 14px;background:#fff"><tr>
<td width="110" style="padding:10px"><a href="{x["url"]}"><img src="{x["img"]}" width="100" alt="" style="display:block;border-radius:6px"></a></td>
<td style="padding:10px 10px 10px 0;font-family:Arial,sans-serif;vertical-align:top">
<div style="font-size:12px;color:#6b7280">{x["lang"]} {x["note"]}</div>
<div style="font-size:16px;font-weight:bold;color:#111827;margin:2px 0 6px">{x["titre"]}</div>
<div style="font-size:22px;font-weight:bold;color:{couleur}">{x["prix"]:.0f} € <span style="font-size:13px;font-weight:normal;color:#6b7280">· {x["offres"]} offres</span>
{f'<span style="background:#16a34a;color:#fff;font-size:12px;padding:2px 8px;border-radius:10px;margin-left:6px">{pct}</span>' if x["deal"] and pct else ""}</div>
{ref}
<div style="font-size:13px;color:#b45309;margin:4px 0 8px">⏰ Fin {x["fin"]} (dans {x["h"]:.0f} h)</div>
<a href="{x["url"]}" style="background:#111827;color:#fff;text-decoration:none;font-size:13px;padding:6px 14px;border-radius:6px">Voir l'enchère</a>
</td></tr></table>'''

def page(rows):
    deals = [x for x in rows if x["deal"]]
    bloc = lambda t, l: f'<h2 style="font-family:Arial,sans-serif;font-size:18px;color:#111827;margin:20px 0 10px">{t}</h2>' + "".join(map(carte, l)) if l else ""
    return ('<div style="background:#f3f4f6;padding:16px"><div style="max-width:620px;margin:auto">'
            f'<div style="font-family:Arial,sans-serif;background:#111827;color:#fff;border-radius:12px;padding:16px"><div style="font-size:20px;font-weight:bold">Enchères GCC · Wizards 🇫🇷 🇬🇧 🇮🇹 &amp; vintage JP 🇯🇵</div>'
            f'<div style="font-size:14px;margin-top:4px;color:#d1d5db">{len(rows)} enchères finissent sous {HEURES:.0f} h · <b style="color:#4ade80">{len(deals)} bonne{"s" if len(deals) > 1 else ""} affaire{"s" if len(deals) > 1 else ""}</b></div></div>'
            + bloc("🔥 Bonnes affaires", deals) + bloc("Autres enchères qui se terminent", [x for x in rows if not x["deal"]])
            + '<div style="font-family:Arial,sans-serif;font-size:11px;color:#9ca3af;text-align:center;margin-top:12px">Bonne affaire = prix actuel ≤ ' + f'{SEUIL:.0%}' + ' de la médiane des ventes des 365 derniers jours. Le prix actuel peut encore monter.</div></div></div>')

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
        m = EmailMessage(); m["Subject"] = f'GCC Wizards FR/JP/EN/IT : {sum(x["deal"] for x in rows)} bonnes affaires / {len(rows)} enchères'
        m["From"], m["To"] = os.environ["SMTP_USER"], os.environ.get("MAIL_TO") or os.environ["SMTP_USER"]; m.set_content(texte); m.add_alternative(page(rows), subtype="html")
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
            s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASS"]); s.send_message(m)

if __name__ == "__main__":
    main()
