#!/usr/bin/env python3
"""eBay.fr : lots de communes/peu communes Wizards, ou rares/holos/éditions 1 à l'unité -> mail quotidien.

API officielle eBay Browse (clés gratuites : developer.ebay.com). Enchères qui finissent bientôt + achats immédiats
mis en ligne ces dernières 24 h (le workflow ne garde pas d'état, d'où la fenêtre glissante).
Env : EBAY_CLIENT_ID, EBAY_CLIENT_SECRET, SMTP_USER, SMTP_PASS, MAIL_TO (sans SMTP_USER -> affiche), HEURES (déf. 48), PRIX_MIN (déf. 15)
"""
import base64, json, os, re, smtplib, unicodedata, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from zoneinfo import ZoneInfo

HEURES = float(os.environ.get("HEURES", 48))
PRIX_MIN = float(os.environ.get("PRIX_MIN", 15))  # prix actuel pour une enchère
LOTS = ["lot cartes pokemon wizards", "lot cartes pokemon set de base", "lot cartes pokemon jungle fossile team rocket",
        "lot cartes pokemon neo genesis", "lot 100 cartes pokemon vintage français"]
UNITES = ["pokemon holo wizards français", "pokemon édition 1 français", "pokemon 1ère édition wizards",
          "pokemon rare wizards français", "pokemon shadowless français", "pokemon holo set de base",
          "pokemon set de base", "pokemon jungle", "pokemon fossile", "pokemon team rocket", "pokemon neo genesis",
          "pokemon neo discovery", "pokemon neo revelation", "pokemon neo destiny", "pokemon gym heroes", "pokemon gym challenge"]
EXCLURE = re.compile(r"proxy|custom|repro|fake|japonais|japanese|korean|chinese|\banglais\b|\bpsa\b|\bcgc\b|\bbgs\b|\bpca\b", re.I)  # ni proxys ni langues hors FR ; gradées à part (GCC)
EST_LOT = re.compile(r"\blots?\b|\b\d{2,}\s*cartes|\bbundle\b|\bcollection\b", re.I)
EST_RARE = re.compile(r"holo|\brare\b|\brares\b|1[èe]re [ée]dition|[ée]dition 1|\b1st\b|shadowless", re.I)
HOLO_OU_RARE = re.compile(r"(?<!non )(?<!non-)holo|\brares?\b", re.I)  # sans l'édition 1, qui laisserait passer les communes
ENERGIE = re.compile(r"[ée]nergi?e|energy", re.I)
NUMERO = re.compile(r"(?<!\d)\d{1,3}\s?/\s?(\d{2,3})(?!\d)")
# totaux des sets Wizards (Base 102, Jungle 64, Fossile 62, Base 2 130, Team Rocket 82, Gym 132, Neo 111/75/64/113, Legendary 110, Aquapolis 147, Skyridge 144 ; Expedition 165 omis car identique à EV 151)
TOTAUX_WIZARDS = {"102", "64", "62", "130", "82", "132", "111", "75", "113", "110", "147", "144"}
# sets récents (comparés sans accents ni majuscules) ; à compléter au fil des sorties
RECENTS = re.compile("|".join([
    "ecarlate et violet", "evolutions a paldea", "flammes obsidiennes", "faille paradoxe", "destinees de paldea", "forces temporelles",
    "mascarade crepusculaire", "fable nebuleuse", "couronne stellaire", "etincelles deferlantes", "evolutions prismatiques",
    "aventures ensemble", "rivalites destinees", "flammes blanches", "foudre noire", "nuit noire", "flammes fantasmagoriques",
    "heros transcendants", "mega.?evolution", "epee et bouclier", "soleil et lune", "zenith supreme", "tempete argentee",
    "origine perdue", "astres radieux", "stars etincelantes", "voltage eclatant", "evolution celeste", "poing de fusion",
    "styles de combat", "regne de glace", "destinees radieuses", "pokemon go", "celebrations", r"\bxy\b",
    # Soleil et Lune / XY / Noir et Blanc / HGSS / Platine / EX (2003-2010 : Nintendo, pas Wizards)
    "ombres ardentes", "tempete celeste", "duo de choc", "alliance infaillible", "lumiere interdite", "majeste des dragons",
    "eclipse cosmique", "invasion carmin", "gardiens ascendants", "legendes brillantes", "poings furieux", "vapeur plasma",
    "rupture turbo", "origines antiques", "ciel rugissant", "impact des destins", "offensive vapeur", "noir et blanc",
    r"black ?& ?white", "heartgold", "soulsilver", "diamant et perle", "platine", "rubis et saphir", "team magma", "team aqua",
    "pokemon 151", r"ev ?151", r"\b(?:ev|sv|eb|swsh|sm|xy|bw|dp|hgss)\s?\d{1,2}(?:\.\d)?\b",
    # raretés / mécaniques modernes (inexistantes à l'ère Wizards)
    "illustration rare", "full art", "alternative art",
    "alt art", "arc-en-ciel", "rainbow", "gold star"]))
# abréviations : titre seulement (dans une description, "EX" = état excellent, "V"/"AR" = bruit)
MODERNES = re.compile(r"\b(?:sar|sir|ir|ur|hr|ar|chr|csr|gx|vmax|vstar|v-?union|v|ex|tera)\b")
SETS_WIZARDS = re.compile(r"set de base|base set|jungle|fossile|team rocket|neo (?:genesis|discovery|revelation|destiny)|gym (?:heroes|challenge)"
                          r"|legendary collection|aquapolis|skyridge|wizards|[ée]dition 1|1[èe]re [ée]dition", re.I)
COMMUNE = re.compile(r"\b(?:peu )?communes?\b|\buncommons?\b|\bcommons?\b", re.I)
sans_accents = lambda t: "".join(c for c in unicodedata.normalize("NFKD", t.lower()) if not unicodedata.combining(c))
now = datetime.now(timezone.utc)
iso = lambda d: d.strftime("%Y-%m-%dT%H:%M:%S.000Z")

def token():
    b = base64.b64encode(f'{os.environ["EBAY_CLIENT_ID"]}:{os.environ["EBAY_CLIENT_SECRET"]}'.encode()).decode()
    r = urllib.request.Request("https://api.ebay.com/identity/v1/oauth2/token", method="POST",
        data=urllib.parse.urlencode({"grant_type": "client_credentials", "scope": "https://api.ebay.com/oauth/api_scope"}).encode(),
        headers={"Authorization": f"Basic {b}", "Content-Type": "application/x-www-form-urlencoded"})
    try:
        return json.load(urllib.request.urlopen(r, timeout=25))["access_token"]
    except urllib.error.HTTPError as e:
        raise SystemExit(f"eBay refuse les clés ({e.code}) : {e.read().decode()[:300]}")

def search(tok, q, filtre, tri):
    p = {"q": q, "filter": filtre + ",priceCurrency:EUR,deliveryCountry:FR", "sort": tri, "limit": 100, "fieldgroups": "EXTENDED"}  # EXTENDED = shortDescription
    r = urllib.request.Request("https://api.ebay.com/buy/browse/v1/item_summary/search?" + urllib.parse.urlencode(p),
        headers={"Authorization": f"Bearer {tok}", "X-EBAY-C-MARKETPLACE-ID": "EBAY_FR"})
    return json.load(urllib.request.urlopen(r, timeout=25)).get("itemSummaries", [])

def garde(titre, desc=""):
    """Lot (co/unco), OU unité rare/holo/éd.1 OU citant un set Wizards (pour ne pas rater 'Mewtwo set de base') ; jamais proxys/récents/énergies seules."""
    texte = f"{titre} {desc}"  # exclusions et positifs sur titre + description ; abréviations/énergies/communes sur le titre seul
    lot = bool(EST_LOT.search(titre))
    if (EXCLURE.search(texte) or RECENTS.search(sans_accents(texte)) or MODERNES.search(sans_accents(titre))
            or (ENERGIE.search(titre) and not lot)):
        return False
    if any(t not in TOTAUX_WIZARDS for t in NUMERO.findall(texte)):  # xx/yyy d'un autre set que Wizards
        return False
    if not lot and COMMUNE.search(titre) and not EST_RARE.search(titre):  # commune à l'unité
        return False
    return lot or bool(EST_RARE.search(texte) or SETS_WIZARDS.search(titre))

def belle_carte(titre):
    """Holo ou rare à l'unité : son enchère est gardée même sous PRIX_MIN, le prix peut encore monter."""
    return bool(HOLO_OU_RARE.search(titre)) and not EST_LOT.search(titre) and not COMMUNE.search(titre)

def normalise(it):
    p = it.get("currentBidPrice") or it["price"]
    fin = it.get("itemEndDate")
    return dict(id=it["itemId"], titre=it["title"], prix=float(p["value"]), offres=it.get("bidCount"), url=it["itemWebUrl"],
                img=(it.get("image") or {}).get("imageUrl", ""), lot=bool(EST_LOT.search(it["title"])),
                fin=datetime.fromisoformat(fin.replace("Z", "+00:00")) if fin else None)

def collecte(tok):
    encheres, directs, vus = [], [], set()
    for q in LOTS + UNITES:
        for filtre, tri, dest in ((f"buyingOptions:{{AUCTION}},itemEndDate:[..{iso(now + timedelta(hours=HEURES))}]", "endingSoonest", encheres),
                                  (f"buyingOptions:{{FIXED_PRICE}},price:[{PRIX_MIN}..],itemStartDate:[{iso(now - timedelta(hours=24))}..]", "newlyListed", directs)):
            for it in search(tok, q, filtre, tri):
                if it["itemId"] not in vus and garde(it["title"], it.get("shortDescription", "")):
                    vus.add(it["itemId"])
                    if (x := normalise(it))["prix"] > PRIX_MIN or dest is encheres and belle_carte(it["title"]):
                        dest.append(x)
    encheres.sort(key=lambda x: x["fin"])
    directs.sort(key=lambda x: x["prix"])
    return encheres, directs

def carte(x):
    fin = f'<div style="font-size:13px;color:#b45309;margin:4px 0 8px">⏰ Fin {x["fin"].astimezone(ZoneInfo("Europe/Paris")):%d/%m %H:%M} · {x["offres"] or 0} offres</div>' if x["fin"] else ""
    return (f'<table width="100%" cellpadding="0" cellspacing="0" style="border:1px solid #e5e7eb;border-radius:12px;margin:0 0 14px;background:#fff"><tr>'
            f'<td width="110" style="padding:10px"><a href="{x["url"]}"><img src="{x["img"]}" width="100" alt="" style="display:block;border-radius:6px"></a></td>'
            f'<td style="padding:10px 10px 10px 0;font-family:Arial,sans-serif;vertical-align:top">'
            f'<div style="font-size:12px;color:#6b7280">{"📦 Lot" if x["lot"] else "🃏 Unité"}</div>'
            f'<div style="font-size:15px;font-weight:bold;color:#111827;margin:2px 0 6px">{x["titre"]}</div>'
            f'<div style="font-size:22px;font-weight:bold;color:#111827">{x["prix"]:.2f} €</div>{fin}'
            f'<a href="{x["url"]}" style="background:#111827;color:#fff;text-decoration:none;font-size:13px;padding:6px 14px;border-radius:6px">Voir sur eBay</a></td></tr></table>')

def page(encheres, directs):
    bloc = lambda t, l: f'<h2 style="font-family:Arial,sans-serif;font-size:18px;margin:20px 0 10px">{t}</h2>' + "".join(map(carte, l[:40])) if l else ""
    return ('<div style="background:#f3f4f6;padding:16px"><div style="max-width:620px;margin:auto">'
            f'<div style="font-family:Arial,sans-serif;background:#111827;color:#fff;border-radius:12px;padding:16px;font-size:20px;font-weight:bold">eBay · Wizards FR<br>'
            f'<span style="font-size:14px;font-weight:normal;color:#d1d5db">{len(encheres)} enchères finissent sous {HEURES:.0f} h · {len(directs)} achats immédiats ajoutés en 24 h</span></div>'
            + bloc("⏰ Enchères qui se terminent", encheres) + bloc("🆕 Achats immédiats (24 h)", directs) + "</div></div>")

def main():
    encheres, directs = collecte(token())
    texte = f"{len(encheres)} enchères / {len(directs)} achats immédiats\n\n" + "\n".join(f'{x["prix"]:.2f}€ {x["titre"]} {x["url"]}' for x in encheres + directs)
    print(texte)
    if os.environ.get("SMTP_USER"):
        m = EmailMessage(); m["Subject"] = f"eBay Wizards FR : {len(encheres)} enchères, {len(directs)} achats immédiats"
        m["From"], m["To"] = os.environ["SMTP_USER"], os.environ.get("MAIL_TO") or os.environ["SMTP_USER"]
        m.set_content(texte); m.add_alternative(page(encheres, directs), subtype="html")
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
            s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASS"]); s.send_message(m)

if __name__ == "__main__":
    for t, ok in (("Lot 50 cartes pokemon wizards communes peu communes", True), ("Dracaufeu holo set de base français", True),
                  ("Pikachu commune set de base", False), ("Lot cartes pokemon proxy custom", False), ("Carte Pokémon 1ère édition Mew", True),
                  ("Lot cartes pokemon japonais", False),
                  ("Dracaufeu holo 4/102 set de base", True), ("Mewtwo set de base", True), ("Artikodin fossile", True), ("Lugia neo genesis", True),
                  ("Pikachu commune set de base", False), ("Carte pokemon dracaufeu", False), ("Lot cartes pokemon", True), ("Dracaufeu holo 006/197 Flammes obsidiennes", False), ("Pikachu rare 58/102", True), ("Lot cartes Flammes Fantasmagoriques", False), ("Display Nuit Noire holo", False), ("Lot cartes Écarlate et Violet", False), ("Dracaufeu holo set de base", True),
                  ("Énergie feu holo rare wizards", False), ("Lot 100 cartes énergie pokemon wizards", True)):
        assert garde(t) == ok, t
    main()
