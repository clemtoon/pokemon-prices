#!/usr/bin/env python3
"""Ventes eBay.fr (enchères et achats immédiats) de toutes les cartes Wizards FR -> table Supabase ebay_ventes.

À chaque passage : enregistre les annonces en ligne, puis relit celles qui sont finies ou ont disparu pour savoir si elles sont vendues, et à quel prix.
Env : EBAY_CLIENT_ID, EBAY_CLIENT_SECRET, SUPABASE_KEY (sans elle : affiche seulement).
"""
import json, os, re, urllib.error, urllib.parse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from difflib import SequenceMatcher
from pathlib import Path

from ebay_pokemon import EST_LOT, RECENTS, ebay, iso, now, sans_accents, token
from gcc_ventes import TABLE, supabase

EBAY = TABLE.replace("gcc_ventes", "ebay_ventes")
SERIES = json.loads((Path(__file__).parent / "docs/cartes_wizards.json").read_text())
MOTS_SERIE = {"Set de base": r"set de base|base set|\bsdb\b", "Jungle": "jungle", "Fossile": "fossile?", "Team Rocket": "team rocket",
              "Neo Genesis": "genesis", "Neo Discovery": "discovery", "Neo Revelation": "revelation", "Neo Destiny": "destiny",
              "Expedition": "expedition", "Aquapolis": "aquapolis",
              # « promo » ou « black star », sans rien qui date d'après Wizards ni « Ancient Mew », une autre carte ; « en promo » est un rabais
              "Promo Black Star Wizards": r"^(?=.*(?:(?<!en )\bpromo|black ?star))(?=.*(?:wizards|wotc|black ?star))(?!.*\b(?:(?:svp?|swsh|sm|xy|bw|dp|hgss|pop|mep?)\d*|20(?:0[4-9]|[12]\d)|ancient|antique)\b)"}
PROMO = "Promo Black Star Wizards"  # numérotées sans total (« Mewtwo 14 ») ; /54 pour avoir le même carte_id que GCC
NUMERO_PROMO = re.compile(r"(?<![\d/.,])\b(?:no?)?0*([1-9]\d?)(?:/5[34])?\b(?![/.,]\d)")
ETRANGER = re.compile(r"\b(?:jpn?|jap|japon\w*|japanese|us|usa|eng|english|anglais\w*|ita?|ital\w*|esp|espagnol\w*|spanish|german|allemand\w*|deutsch"
                      r"|chinois\w*|chinese|coreen\w*|korean|portugais\w*|neerlandais\w*|dutch)\b")
EN_ANGLAIS = re.compile(r"\bEN\b(?! (?:FR|BON|TR|EXC|PARF|[ÉE]TAT))")  # majuscules seulement : « en français », « en bon état » sont des cartes françaises
FAUX = re.compile(r"proxy|custom|\brepro|fake|fan ?art|(?<!energie )(?<!cube de )metal|celebration|classic|30 ?ans|topps|booster|display|\bdeck\b|sleeve seul|jumbo")
NUMERO = re.compile(r"(?<![\d/])(h?\d{1,3})\s?/\s?(\d{2,3})(?!\d)")
ED1 = re.compile(r"\b(?:edition|ed)\.? ?1\b|\b(?:1|1ere|1er|1re|1st|premiere) ?(?:edition|ed)\b")
ED2 = re.compile(r"\b(?:edition|ed)\.? ?2\b|\b(?:2|2eme|2e|2nd|deuxieme) ?(?:edition|ed)\b|unlimited|illimitee")
GRADEE = re.compile(r"\b(psa|pca|cgc|cgg|bgs|sgc|ccc|ca|afg)(?![a-z])(?:\D{0,10}?(10|\d(?:[.,]5)?)(?![\d/]))?")
ETATS = [("PO", r"\bpoor\b|mauvais etat|abimee?"), ("LP", r"light(?:ly)? played|\blp\b"), ("PL", r"\bplayed\b|\bpl\b|\bjouee?\b"),
         ("NM", r"\bnm\b|near ?mint|proche du neuf"), ("MT", r"\bmint\b"), ("EX", r"\bexc?\b\+?|excellente?"),
         ("TBE", r"\btbe\b|tres bon etat"), ("GD", r"\bgd\b|\bgood\b|\bbe\b|bon etat")]

ETATS_LONGS = [("PO", r"mauvais etat|tres abimee?"), ("LP", r"lightly played"), ("NM", r"near mint|proche du neuf|quasi neuve?"),
                ("EX", r"excellent etat|etat excellent"), ("TBE", r"tres bon etat"), ("GD", r"bon etat")]
ETATS_EBAY = {"Near Mint": "NM", "Lightly Played": "EX", "Moderately Played": "GD", "Heavily Played": "PO"}
RELEVE = 2000  # appels à prévoir pour relever toutes les annonces en ligne (1 700 mesurés)
FRANCOPHONES = {"FR", "BE", "CH", "LU", "MC"}

def propre(t):
    return re.sub(r"[^a-z0-9/+.,]+", " ", sans_accents(t))

def nomme(nom, titre):
    """Le nom de la carte est-il dans le titre ? Tolère une faute de frappe (Wattouat, Élector)."""
    n, mots = propre(nom).split(), titre.split()
    return any(SequenceMatcher(None, " ".join(n), " ".join(mots[i:i + len(n)])).ratio() >= 0.85 for i in range(len(mots)))

def identifie(titre):
    """Titre d'annonce -> carte, ou None si lot, carte étrangère, série récente ou carte ambiguë."""
    t = propre(titre)
    if EST_LOT.search(titre) or ETRANGER.search(t) or EN_ANGLAIS.search(titre) or FAUX.search(t) or RECENTS.search(sans_accents(titre)):
        return None
    if len(set(NUMERO.findall(t))) > 1:  # deux cartes dans l'annonce
        return None
    citees = [s for s, m in MOTS_SERIE.items() if re.search(m, t)]
    num = NUMERO.search(t)
    if num and not (PROMO in citees and num[2] in ("53", "54")):  # le nom doit confirmer le numéro : d'autres séries ont les mêmes totaux
        n = num[1].lstrip("0").upper()
        trouves = [(s, n) for s, d in SERIES.items() if d["total"] == int(num[2]) and n in d["cartes"] and nomme(d["cartes"][n], t)]
    else:
        trouves = [(s, n) for s in citees for n, nom in SERIES[s]["cartes"].items() if nomme(nom, t)]
        if PROMO in citees:
            nums = set(NUMERO_PROMO.findall(GRADEE.sub(" ", ED2.sub(" ", ED1.sub(" ", t)))))
            # sans numéro, « black star » seul peut être une promo récente
            trouves = [(s, n) for s, n in trouves if s != PROMO or (n in nums if nums else re.search("wizards|wotc", t))]
        # "Dracaufeu" est aussi dans "Dracaufeu obscur" : le nom le plus long l'emporte
        long = max((len(SERIES[s]["cartes"][n]) for s, n in trouves), default=0)
        trouves = [(s, n) for s, n in trouves if len(SERIES[s]["cartes"][n]) == long]
        if len(trouves) == 2 and PROMO not in citees and re.search(r"\bholo", t) and not re.search(r"non holo|reverse", t):
            trouves = trouves[:1]  # même Pokémon en holo et en rare : la holo a le plus petit numéro
    if len(trouves) != 1:
        return None
    (serie, n), g = trouves[0], GRADEE.search(ED2.sub(" ", ED1.sub(" ", t)))  # « PCA Edition 1 » n'est pas une note 1
    return dict(carte=SERIES[serie]["cartes"][n], serie=serie, carte_id=f'{n}/{SERIES[serie]["total"]}',
                edition="Edition 1" if ED1.search(t) else "Unlimited" if ED2.search(t) else None,
                societe_gradation=g[1].upper() if g else None, note=g[2].replace(",", ".") if g and g[2] else None,
                etat=None if g else next((e for e, m in ETATS if re.search(m, t)), None))

def etat_infere(titre, description, it):
    """État et sa source : titre, puis description (mots entiers seulement), puis le champ rempli par le vendeur."""
    for source, texte, motifs in (("titre", titre, ETATS), ("description", description or "", ETATS_LONGS)):
        t = propre(texte)
        e = next((e for e, m in motifs if re.search(m, t)), None)
        if e:
            return e, source
    for d in it.get("conditionDescriptors") or []:
        for v in d["values"]:
            for debut, e in ETATS_EBAY.items():
                if v["content"].startswith(debut):
                    return e, "eBay"
    return None, None

def photos(it):
    """Toutes les photos de l'annonce, dans l'ordre du vendeur (eBay ne les donne qu'à la relecture)."""
    return [p["imageUrl"] for p in [it.get("image"), *(it.get("additionalImages") or [])] if p and p.get("imageUrl")]

def ligne(it):
    """Résultat de recherche -> ligne à suivre, ou None."""
    if it["itemLocation"].get("country") not in FRANCOPHONES and not re.search(r"\b(?:fr|vf|franc\w*)\b", propre(it["title"])):
        return None  # "Mewtwo 10/102" vendu depuis Londres est une carte anglaise
    c, enchere = identifie(it["title"]), "AUCTION" in it["buyingOptions"]
    port = ((it.get("shippingOptions") or [{}])[0].get("shippingCost") or {}).get("value")
    return c and dict(id=it["itemId"], titre=it["title"], **c, etat_ebay=it.get("condition"), type_vente="ENCHERE" if enchere else "DIRECT",
                      montant=float((it.get("currentBidPrice") or it["price"])["value"]), port=float(port) if port else None,
                      offre_possible="BEST_OFFER" in it["buyingOptions"], nb_offres=it.get("bidCount") or 0,
                      date_fin=it.get("itemEndDate") if enchere else None, vu_le=iso(now),
                      url=it["itemWebUrl"].split("?")[0], image_url=(it.get("image") or {}).get("imageUrl"))

def recherches():
    """Enchères par nom (peu nombreuses), achats immédiats par carte (sinon noyés dans les cartes modernes)."""
    # 4 jours d'avance : quelques passages manqués ne font rater aucune enchère
    encheres = {"filter": f"buyingOptions:{{AUCTION}},itemEndDate:[..{iso(now + timedelta(days=4))}]"}
    for nom in sorted({n.strip(" _") for d in SERIES.values() for n in d["cartes"].values()}):
        yield {"q": f"pokemon {nom}", **encheres}
    for nom in sorted({nom.strip(" _") for nom in SERIES[PROMO]["cartes"].values()}):  # numéro seul : trop vague pour la recherche
        for mots in ("wizards", "black star"):
            yield {"q": f"{nom} promo {mots}", "filter": "buyingOptions:{FIXED_PRICE}", "category_ids": "183454"}
    for serie, d in SERIES.items():
        for n, nom in d["cartes"].items() if serie != PROMO else ():
            yield {"q": f'{nom} {n}/{d["total"]}', "filter": "buyingOptions:{FIXED_PRICE}", "category_ids": "183454"}

def cherche(tok, p):
    p, res = {**p, "filter": p["filter"] + ",priceCurrency:EUR,deliveryCountry:FR", "limit": 200, "offset": 0}, []
    while True:
        d = ebay(tok, "item_summary/search?" + urllib.parse.urlencode(p))
        res += d.get("itemSummaries", [])
        p["offset"] += 200
        if p["offset"] >= min(d.get("total", 0), 2000):
            return res

def collecte(tok, bilan):
    vus, lignes = set(), {}
    def une(p):
        try:
            return cherche(tok, p)
        except OSError as e:
            print("Recherche ratée :", p["q"], e)
    with ThreadPoolExecutor(4) as ex:
        for res in ex.map(une, recherches()):
            bilan["erreurs"] += res is None
            vus.update(it["itemId"] for it in res or [])
            lignes.update((l["id"], l) for l in map(ligne, res or []) if l)
    bilan.update(vues=len(vus), reconnues=len(lignes))
    return lignes

def cloture(x, it):
    """Ligne suivie + annonce relue -> ligne à jour. it=None : eBay ne la montre plus, prix final inconnu."""
    if it is None:
        return {**x, "statut": "perdue"}
    dispo, offres = (it.get("estimatedAvailabilities") or [{}])[0], it.get("bidCount") or 0
    vendue = dispo.get("estimatedAvailabilityStatus") == "OUT_OF_STOCK" and (dispo.get("estimatedSoldQuantity") or 0) > 0
    fin = it.get("endedTime") or it.get("itemEndDate")
    if not vendue:
        finie = dispo.get("estimatedAvailabilityStatus") == "OUT_OF_STOCK" or (fin and fin < iso(now))
        # une enchère avec offres peut mettre quelques heures à passer en vendue
        attendre = offres and it.get("reservePriceMet") is not False and fin and fin > iso(now - timedelta(days=1))
        return {**x, "vu_le": iso(now), "statut": "invendue" if finie and not attendre else "suivie"}
    langue = next((a["value"] for a in it.get("localizedAspects") or [] if a["name"] == "Langue"), "Français")
    x = {**x, "vu_le": iso(now), "statut": "vendue" if "fran" in langue.lower() else "ecartee", "nb_offres": offres, "photos": photos(it),
         "date_fin": min(fin or iso(now), iso(now)), "montant": float((it["currentBidPrice"] if offres else it["price"])["value"])}
    for d in it.get("conditionDescriptors") or []:  # société et note absentes du titre
        for v in d["values"]:
            if d["name"].startswith("Société") and (s := re.search(r"\((\w+)\)", v["content"])):
                x["societe_gradation"] = x["societe_gradation"] or s[1]
            elif d["name"] == "Note" and re.fullmatch(r"[\d.]+", v["content"]):
                x["note"] = x["note"] or v["content"]
    if not x["societe_gradation"]:
        x["etat"], x["etat_source"] = etat_infere(x["titre"], it.get("shortDescription"), it)
    return x

def relire(tok, lignes, bilan):
    """Une par une : l'appel groupé d'eBay est réservé à certains comptes."""
    def une(x):
        try:
            return cloture(x, ebay(tok, "item/" + urllib.parse.quote(x["id"], safe="")))
        except OSError as e:
            if getattr(e, "code", None) == 404:
                return cloture(x, None)
            bilan["erreurs"] += 1  # reste suivie, relue au prochain passage
    with ThreadPoolExecutor(4) as ex:
        return [x for x in ex.map(une, lignes) if x]

def quota(tok):
    """Appels eBay restants aujourd'hui (5 000 par jour, remis à zéro à 8 h UTC)."""
    d = ebay(tok, "/developer/analytics/v1_beta/rate_limit/?api_name=browse&api_context=buy")
    reste = next(x["rates"][0]["remaining"] for x in d["rateLimits"][0]["resources"] if x["name"] == "buy.browse")
    if reste:
        return reste
    try:  # après la remise à zéro, ce compteur reste à 0 jusqu'à la première recherche : on la fait
        ebay(tok, "item_summary/search?q=pokemon&limit=1")
    except urllib.error.HTTPError as e:
        if e.code != 429:
            raise
        return 0
    return 5000

def tout(params):
    """Lit la table par pages de 1 000."""
    res = []
    while True:
        page = supabase("GET", f"?{params}&order=id&limit=1000&offset={len(res)}", table=EBAY)
        res += page
        if len(page) < 1000:
            return res

def envoyer(lignes):
    for i in range(0, len(lignes), 500):
        supabase("POST", "?on_conflict=id", lignes[i:i + 500], EBAY)

def main():
    cle, tok = os.environ.get("SUPABASE_KEY"), token()
    if not cle and os.environ.get("GITHUB_ACTIONS"):
        raise SystemExit("Secret SUPABASE_KEY absent : Settings > Secrets and variables > Actions")
    bilan = Counter(erreurs=0)
    # pas de quoi tout relever : on relit seulement les enchères finies, le passage suivant fera le reste
    restant = quota(tok)
    complet = restant >= RELEVE
    lignes = collecte(tok, bilan) if complet else {}
    if not cle:
        return print("\n".join(f'{l["montant"]:.2f}€ {l["serie"]} {l["carte_id"]} {l["carte"]} | {l["titre"]}' for l in lignes.values()))
    envoyer(list(lignes.values()))  # la base refuse d'écraser une annonce déjà terminée ou corrigée à la main
    # à relire : enchères finies, achats immédiats sortis de la recherche
    colonnes = "select=*&statut=eq.suivie"
    a_relire = tout(f"{colonnes}&type_vente=eq.ENCHERE&date_fin=lt.{iso(now)}")
    if complet:
        a_relire += sorted(tout(f"{colonnes}&type_vente=eq.DIRECT&vu_le=lt.{iso(now)}"), key=lambda x: x["vu_le"])
    possibles = max(0, restant - RELEVE * complet - 50)  # 50 appels gardés pour le mail du soir
    closes = relire(tok, a_relire[:possibles], bilan)
    envoyer(closes)
    statuts = Counter(x["statut"] for x in closes)
    ligne_bilan = dict(debut=iso(now), vues=bilan["vues"], reportees=len(a_relire[possibles:]), reconnues=bilan["reconnues"], nouvelles=len(tout(f"select=id&created_at=gte.{iso(now)}")),
                       vendues=statuts["vendue"], invendues=statuts["invendue"], perdues=statuts["perdue"], ecartees=statuts["ecartee"], erreurs=bilan["erreurs"])
    supabase("POST", "", ligne_bilan, TABLE.replace("gcc_ventes", "ebay_passages"))
    print(ligne_bilan, "| relues :", len(a_relire))
    if bilan["erreurs"] > 100:
        raise SystemExit("Trop d'appels eBay ratés : passage incomplet")  # GitHub prévient par mail

if __name__ == "__main__":
    main()
