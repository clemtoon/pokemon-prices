#!/usr/bin/env python3
"""Enchères eBay.fr de toutes les cartes Wizards FR -> table Supabase privée ebay_ventes.

Chaque nuit : enregistre les enchères qui finissent sous 48 h, puis relit celles qui sont closes pour noter le prix final.
Env : EBAY_CLIENT_ID, EBAY_CLIENT_SECRET, SUPABASE_KEY (sans elle : affiche seulement).
"""
import json, os, re, urllib.error, urllib.parse, urllib.request
from collections import Counter
from datetime import timedelta
from difflib import SequenceMatcher
from pathlib import Path

from ebay_pokemon import EST_LOT, RECENTS, iso, now, sans_accents, search, token
from gcc_ventes import TABLE, supabase

EBAY = TABLE.replace("gcc_ventes", "ebay_ventes")
SERIES = json.loads(Path(__file__).with_name("cartes_wizards.json").read_text())
MOTS_SERIE = {"Set de base": r"set de base|base set|\bsdb\b", "Jungle": "jungle", "Fossile": "fossile?", "Team Rocket": "team rocket",
              "Neo Genesis": "genesis", "Neo Discovery": "discovery", "Neo Revelation": "revelation", "Neo Destiny": "destiny",
              "Expedition": "expedition", "Aquapolis": "aquapolis"}
ETRANGER = re.compile(r"\b(?:jpn?|jap|japon\w*|japanese|us|usa|eng?|english|anglais\w*|ita?|ital\w*|esp|espagnol\w*|spanish|german|allemand\w*|deutsch"
                      r"|chinois\w*|chinese|coreen\w*|korean|portugais\w*|neerlandais\w*|dutch)\b")
FAUX = re.compile(r"proxy|custom|\brepro|fake|fan ?art|metal|celebration|classic|30 ?ans|topps|booster|display|\bdeck\b|sleeve seul|jumbo")
NUMERO = re.compile(r"(?<![\d/])(h?\d{1,3})\s?/\s?(\d{2,3})(?!\d)")
ED1 = re.compile(r"\b(?:edition|ed)\.? ?1\b|\b(?:1|1ere|1er|1re|1st|premiere) ?(?:edition|ed)\b")
ED2 = re.compile(r"\b(?:edition|ed)\.? ?2\b|\b(?:2|2eme|2e|2nd|deuxieme) ?(?:edition|ed)\b|unlimited|illimitee")
GRADEE = re.compile(r"\b(psa|pca|cgc|cgg|bgs|sgc|ccc|ca|afg)(?![a-z])(?:\D{0,10}?(10|\d(?:[.,]5)?)(?![\d/]))?")
ETATS = [("PO", r"\bpoor\b|mauvais etat|abimee?"), ("LP", r"light(?:ly)? played|\blp\b"), ("PL", r"\bplayed\b|\bpl\b|\bjouee?\b"),
         ("NM", r"\bnm\b|near ?mint|proche du neuf"), ("MT", r"\bmint\b"), ("EX", r"\bexc?\b\+?|excellente?"),
         ("TBE", r"\btbe\b|tres bon etat"), ("GD", r"\bgd\b|\bgood\b|\bbe\b|bon etat")]

def propre(t):
    return re.sub(r"[^a-z0-9/+.,]+", " ", sans_accents(t))

def nomme(nom, titre):
    """Le nom de la carte est-il dans le titre ? Tolère une faute de frappe (Wattouat, Élector)."""
    n, mots = propre(nom).split(), titre.split()
    return any(SequenceMatcher(None, " ".join(n), " ".join(mots[i:i + len(n)])).ratio() >= 0.85 for i in range(len(mots)))

def identifie(titre):
    """Titre d'annonce -> carte, ou None si lot, carte étrangère, série récente ou carte ambiguë."""
    t = propre(titre)
    if EST_LOT.search(titre) or ETRANGER.search(t) or FAUX.search(t) or RECENTS.search(sans_accents(titre)):
        return None
    citees = [s for s, m in MOTS_SERIE.items() if re.search(m, t)]
    num = NUMERO.search(t)
    if num:  # le nom doit confirmer le numéro : d'autres séries ont les mêmes totaux
        n = num[1].lstrip("0").upper()
        trouves = [(s, n) for s, d in SERIES.items() if d["total"] == int(num[2]) and n in d["cartes"] and nomme(d["cartes"][n], t)]
    else:
        trouves = [(s, n) for s in citees for n, nom in SERIES[s]["cartes"].items() if nomme(nom, t)]
        # "Dracaufeu" est aussi dans "Dracaufeu obscur" : le nom le plus long l'emporte
        long = max((len(SERIES[s]["cartes"][n]) for s, n in trouves), default=0)
        trouves = [(s, n) for s, n in trouves if len(SERIES[s]["cartes"][n]) == long]
        if len(trouves) == 2 and re.search(r"\bholo", t) and not re.search(r"non holo|reverse", t):
            trouves = trouves[:1]  # même Pokémon en holo et en rare : la holo a le plus petit numéro
    if len(trouves) != 1:
        return None
    (serie, n), g = trouves[0], GRADEE.search(t)
    return dict(carte=SERIES[serie]["cartes"][n], serie=serie, carte_id=f'{n}/{SERIES[serie]["total"]}',
                edition="Edition 1" if ED1.search(t) else "Unlimited" if ED2.search(t) else None,
                societe_gradation=g[1].upper() if g else None, note=g[2].replace(",", ".") if g and g[2] else None,
                etat=None if g else next((e for e, m in ETATS if re.search(m, t)), None))

def ligne(it):
    c = identifie(it["title"])
    port = ((it.get("shippingOptions") or [{}])[0].get("shippingCost") or {}).get("value")
    return c and dict(id=it["itemId"], titre=it["title"], **c, etat_ebay=it.get("condition"),
                      montant=float((it.get("currentBidPrice") or it["price"])["value"]), port=float(port) if port else None,
                      nb_offres=it.get("bidCount") or 0, fin_enchere=it["itemEndDate"], statut="suivie",
                      url=it["itemWebUrl"].split("?")[0], image_url=(it.get("image") or {}).get("imageUrl"))

def collecte(tok):
    filtre, lignes, vus = f"buyingOptions:{{AUCTION}},itemEndDate:[{iso(now)}..{iso(now + timedelta(hours=48))}]", {}, set()
    for nom in sorted({n for d in SERIES.values() for n in d["cartes"].values()}):
        # shortcut: 100 enchères max par nom, paginer si le message ci-dessous revient souvent
        res = search(tok, f"pokemon {nom}", filtre, "endingSoonest")
        if len(res) == 100:
            print(f"{nom} : 100 résultats, les suivants seront vus la nuit prochaine")
        vus.update(it["itemId"] for it in res)
        lignes.update((l["id"], l) for l in map(ligne, res) if l)
    print(f"{len(vus)} enchères vues, {len(lignes)} reconnues")
    return list(lignes.values())

def cloture(tok, x):
    """Prix final d'une enchère terminée ; 'perdue' si eBay ne la montre plus (montant = dernier prix vu, pas le prix final)."""
    r = urllib.request.Request("https://api.ebay.com/buy/browse/v1/item/" + urllib.parse.quote(x["id"], safe=""),
        headers={"Authorization": f"Bearer {tok}", "X-EBAY-C-MARKETPLACE-ID": "EBAY_FR"})
    try:
        it = json.load(urllib.request.urlopen(r, timeout=25))
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
        return {**x, "statut": "perdue"}
    offres = it.get("bidCount") or 0
    vendue = offres > 0 and it.get("reservePriceMet") is not False
    return {**x, "statut": "vendue" if vendue else "invendue", "nb_offres": offres,
            "montant": float((it.get("currentBidPrice") or it["price"])["value"])}

def main():
    cle, tok = os.environ.get("SUPABASE_KEY"), token()
    if not cle and os.environ.get("GITHUB_ACTIONS"):
        raise SystemExit("Secret SUPABASE_KEY absent : Settings > Secrets and variables > Actions")
    lignes = collecte(tok)
    if not cle:
        return print("\n".join(f'{l["montant"]:.2f}€ {l["serie"]} {l["carte_id"]} {l["carte"]} | {l["titre"]}' for l in lignes))
    for i in range(0, len(lignes), 500):
        supabase("POST", "?on_conflict=id", lignes[i:i + 500], EBAY)
    closes = [cloture(tok, x) for x in supabase("GET", f"?statut=eq.suivie&fin_enchere=lt.{iso(now)}&order=fin_enchere&limit=1000", table=EBAY)]
    if closes:
        supabase("POST", "?on_conflict=id", closes, EBAY)
    print("Closes :", dict(Counter(x["statut"] for x in closes)))

if __name__ == "__main__":
    main()
