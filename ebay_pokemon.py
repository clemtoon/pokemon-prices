#!/usr/bin/env python3
"""eBay.fr : lots de communes/peu communes Wizards, ou rares/holos/éditions 1 à l'unité (communes et énergies : édition 1 seulement) -> mail quotidien.

API officielle eBay Browse (clés gratuites : developer.ebay.com). Enchères qui finissent bientôt + achats immédiats
récents (le workflow ne garde pas d'état, d'où la fenêtre glissante).
Env : EBAY_CLIENT_ID, EBAY_CLIENT_SECRET, SMTP_USER, SMTP_PASS, MAIL_TO (sans SMTP_USER -> affiche), HEURES (déf. 48), PRIX_MIN (déf. 15)
"""
import base64, json, os, re, time, unicodedata, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import charte_mail as charte

HEURES = float(os.environ.get("HEURES", 48))
HEURES_ACHATS = 30  # plus de 24 : GitHub démarre parfois plus tard que la veille ; quelques annonces reviennent deux fois
MAX_MAIL = 40  # annonces par liste : au-delà, Gmail tronque le mail
PRIX_MIN = float(os.environ.get("PRIX_MIN", 15))  # prix actuel pour une enchère
LOTS = ["lot cartes pokemon wizards", "lot cartes pokemon set de base", "lot cartes pokemon jungle fossile team rocket",
        "lot cartes pokemon neo genesis", "lot 100 cartes pokemon vintage français"]
UNITES = ["pokemon holo wizards français", "pokemon édition 1 français", "pokemon 1ère édition wizards",
          "pokemon rare wizards français", "pokemon shadowless français", "pokemon holo set de base",
          "pokemon set de base", "pokemon jungle", "pokemon fossile", "pokemon team rocket", "pokemon neo genesis",
          "pokemon neo discovery", "pokemon neo revelation", "pokemon neo destiny", "pokemon gym heroes", "pokemon gym challenge", "pokemon expedition wizards"]
EXCLURE = re.compile(r"proxy|custom|repro|fake|japonais|japanese|korean|chinese|\banglais\b|\bpsa\b|\bcgc\b|\bbgs\b|\bpca\b", re.I)  # ni proxys ni langues hors FR ; gradées à part (GCC)
EST_LOT = re.compile(r"\blots?\b|\b\d{2,}\s*cartes|\bbundle\b|\bcollection\b", re.I)
EST_RARE = re.compile(r"holo|\brare\b|\brares\b|1[èe]re [ée]dition|[ée]dition 1|\b1st\b|shadowless", re.I)
HOLO_OU_RARE = re.compile(r"(?<!non )(?<!non-)holo|\brares?\b", re.I)  # sans l'édition 1, qui laisserait passer les communes
ENERGIE = re.compile(r"[ée]nergi?e|energy", re.I)
NUMERO = re.compile(r"(?<!\d)\d{1,3}\s?/\s?(\d{2,3})(?!\d|\s?h(?:eures?)?\b)")  # pas « envoi sous 24/48h »
# totaux des sets Wizards (Base 102, Jungle 64, Fossile 62, Base 2 130, Team Rocket 82, Gym 132, Neo 111/75/64/105 et ses brillantes jusqu'à 113, Legendary 110, Aquapolis 147, Skyridge 144 ; Expedition 165, identique à EV 151, seulement si le titre dit Expedition)
TOTAUX_WIZARDS = {"102", "64", "62", "130", "82", "132", "111", "75", "105", "113", "110", "147", "144"}
VIDE = re.compile(r"\bvides?\b|\bempty\b")  # boosters et decks sans leurs cartes ; les scellés restent
EXPEDITION = re.compile(r"\bexpedition\b(?! (?:rapide|soignee|offerte|gratuite|suivie|sous|en))")  # la série, pas l'envoi
# sets récents (comparés sans accents ni majuscules) ; à compléter au fil des sorties
RECENTS = re.compile("|".join([
    "ecarlate et violet", "evolutions a paldea", "flammes obsidiennes", "faille paradoxe", "destinees de paldea", "forces temporelles",
    "mascarade crepusculaire", "fable nebuleuse", "couronne stellaire", "etincelles deferlantes", "evolutions prismatiques",
    "aventures ensemble", "rivalites destinees", "flammes blanches", "foudre noire", "nuit noire", "flammes fantasmagoriques",
    "heros transcendants", "mega.?evolution", "epee et bouclier", "soleil et lune", "zenith supreme", "tempete argentee",
    "origine perdue", "astres radieux", "stars etincelantes", "voltage eclatant", "evolution celeste", "poing de fusion",
    "styles de combat", "regne de glace", "destinees radieuses", r"\bpokemon go\b", "celebrations", r"\bxy\b",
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
# règles communes avec ebay_ventes, appliquées au titre passé par propre()
ETRANGER = re.compile(r"\b(?:jpn?|jap|japon\w*|japanese|us|usa|eng|english|anglais\w*|ita?|ital\w*|esp|espagnol\w*|spanish|german|allemand\w*|deutsch"
                      r"|chinois\w*|chinese|coreen\w*|korean|portugais\w*|neerlandais\w*|dutch)\b")
EN_ANGLAIS = re.compile(r"(?<!FR/)\bEN\b(?! (?:FR|BON|TR|EXC|PARF|[ÉE]TAT))")  # majuscules seulement : « en français », « en bon état » sont des cartes françaises
FAUX = re.compile(r"proxy|custom|\brepro|fake|fan ?art|(?<!energie )(?<!cube de )metal(?:l\w*)?\b|celebration|classic|(?<!il y a )(?<!plus de )\b(?:25|30) ?(?:ans|(?:e|eme|th)? ?anniv)|topps|display|jumbo|peluche(?! melofee)")
GRADEE = re.compile(r"\b(psa|pca|cgc|cgg|bgs|sgc|ccc|ca|afg|mnt(?= ?(?:10|\d(?:[.,]5)?)\b(?!/)))(?![a-z])(?:\D{0,10}?(10|\d(?:[.,]5)?)(?![\d/]))?")  # MNT sans note : simple abréviation de mint
ED1 = re.compile(r"\b(?:editi?ons?|edit?|ed)\.? ?(?:n ?)?1\b(?!/)|\b(?:1|1 ?ere|1 ?er|1 ?re|1 ?e|premiere|first)\.? ?ed(?:i|it|iti|ition)?\b|\b1 ?st\b|\b1a\b")
NUMERO_CARTE = re.compile(r"(?<![\d/])(h?\d{1,3})\s?/\s?(\d{2,3})(?!\d)")
COURANTES = json.loads((Path(__file__).parent / "courantes.json").read_text())  # communes, peu communes et énergies (raretés TCGdex) : gardées seulement en édition 1
now = datetime.now(timezone.utc)
iso = lambda d: d.strftime("%Y-%m-%dT%H:%M:%S.000Z")

def courante(titre):
    """Commune, peu commune ou énergie d'après son numéro, sinon d'après les mots du titre."""
    # shortcut: 64 et 132 servent à deux séries, une carte rare dans l'une des deux est gardée ; lire la série du titre si trop de communes passent
    nums = [(n.lstrip("0").upper(), int(total)) for n, total in NUMERO_CARTE.findall(propre(titre))]
    if nums and all(total in {s["total"] for s in COURANTES.values()} for _, total in nums):
        return all(n in s["numeros"] for n, total in nums for s in COURANTES.values() if s["total"] == total)
    return bool(ENERGIE.search(titre) or COMMUNE.search(titre) and not EST_RARE.search(titre))

def propre(t):
    return re.sub(r"[^a-z0-9/+.,]+", " ", sans_accents(t))

def token():
    b = base64.b64encode(f'{os.environ["EBAY_CLIENT_ID"]}:{os.environ["EBAY_CLIENT_SECRET"]}'.encode()).decode()
    r = urllib.request.Request("https://api.ebay.com/identity/v1/oauth2/token", method="POST",
        data=urllib.parse.urlencode({"grant_type": "client_credentials", "scope": "https://api.ebay.com/oauth/api_scope"}).encode(),
        headers={"Authorization": f"Basic {b}", "Content-Type": "application/x-www-form-urlencoded"})
    try:
        return json.load(urllib.request.urlopen(r, timeout=25))["access_token"]
    except urllib.error.HTTPError as e:
        raise SystemExit(f"eBay refuse les clés ({e.code}) : {e.read().decode()[:300]}")

def ebay(tok, chemin):
    r = urllib.request.Request(urllib.parse.urljoin("https://api.ebay.com/buy/browse/v1/", chemin),
        headers={"Authorization": f"Bearer {tok}", "X-EBAY-C-MARKETPLACE-ID": "EBAY_FR"})
    for essai in range(3):
        try:
            return json.load(urllib.request.urlopen(r, timeout=30))
        except urllib.error.HTTPError as e:
            if e.code < 500 or essai == 2:
                raise
        except OSError:  # coupure réseau
            if essai == 2:
                raise
        time.sleep(2)

def search(tok, q, filtre, tri):
    p = {"q": q, "filter": filtre + ",priceCurrency:EUR,deliveryCountry:FR", "sort": tri, "limit": 100, "fieldgroups": "EXTENDED"}  # EXTENDED = shortDescription
    return ebay(tok, "item_summary/search?" + urllib.parse.urlencode(p)).get("itemSummaries", [])

def garde(titre, desc=""):
    """Lot (co/unco), OU unité rare/holo/éd.1 OU citant un set Wizards (pour ne pas rater 'Mewtwo set de base') ; jamais proxys/récents, ni commune/peu commune/énergie seule hors édition 1."""
    texte = f"{titre} {desc}"  # exclusions, édition 1 et positifs sur titre + description ; abréviations et raretés sur le titre seul
    lot = bool(EST_LOT.search(titre))
    modernes = set(MODERNES.findall(sans_accents(titre)))
    if SETS_WIZARDS.search(titre):
        modernes.discard("ex")  # « EX » = excellent état
    if (EXCLURE.search(texte) or RECENTS.search(sans_accents(texte)) or modernes
            or ETRANGER.search(propre(titre)) or EN_ANGLAIS.search(titre) or FAUX.search(propre(titre)) or VIDE.search(propre(titre)) or GRADEE.search(propre(titre))):
        return False
    totaux = NUMERO.findall(texte)
    expedition = "165" in totaux and bool(EXPEDITION.search(propre(titre)))
    if any(t not in TOTAUX_WIZARDS and not (t == "165" and expedition) for t in totaux):  # xx/yyy d'un autre set que Wizards
        return False
    ed1 = bool(ED1.search(propre(texte)))
    if not lot and not ed1 and courante(titre):
        return False
    return lot or expedition or ed1 or bool(EST_RARE.search(texte) or SETS_WIZARDS.search(titre))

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
                                  (f"buyingOptions:{{FIXED_PRICE}},price:[{PRIX_MIN}..],itemStartDate:[{iso(now - timedelta(hours=HEURES_ACHATS))}..]", "newlyListed", directs)):
            for it in search(tok, q, filtre, tri):
                if it["itemId"] not in vus and garde(it["title"], it.get("shortDescription", "")):
                    vus.add(it["itemId"])
                    if (x := normalise(it))["prix"] > PRIX_MIN or dest is encheres and belle_carte(it["title"]):
                        dest.append(x)
    encheres.sort(key=lambda x: x["fin"])
    directs.sort(key=lambda x: x["prix"])
    return encheres, directs

def carte(x):
    fin = f'Fin {x["fin"].astimezone(ZoneInfo("Europe/Paris")):%d/%m %H:%M} · {charte.compte(x["offres"] or 0, "offre")}' if x["fin"] else ""
    return charte.carte(x["url"], x["img"], x["titre"], f'{x["prix"]:.2f} €'.replace(".", ","), haut=charte.pastille("Lot" if x["lot"] else "Unité"), fin=fin)

def bloc(titre, l):
    return charte.bloc(titre + (f" : {MAX_MAIL} affichées sur {len(l)}" if len(l) > MAX_MAIL else ""), [carte(x) for x in l[:MAX_MAIL]])

def page(encheres, directs):
    return charte.page("eBay · Wizards FR", f"{charte.compte(len(encheres), 'enchère')} à moins de {HEURES:.0f} h de la fin · {charte.compte(len(directs), 'achat immédiat')} en {HEURES_ACHATS} h",
                       bloc("Enchères qui se terminent", encheres) + bloc(f"Achats immédiats ({HEURES_ACHATS} h)", directs))

def main():
    encheres, directs = collecte(token())
    texte = f"{len(encheres)} enchères / {len(directs)} achats immédiats\n\n" + "\n".join(f'{x["prix"]:.2f}€ {x["titre"]} {x["url"]}' for x in encheres + directs)
    print(texte)
    charte.envoyer(f"eBay Wizards FR : {charte.compte(len(encheres), 'enchère')}, {charte.compte(len(directs), 'achat immédiat')}", texte, page(encheres, directs))

if __name__ == "__main__":
    main()
