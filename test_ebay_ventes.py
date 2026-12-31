"""python3 test_ebay_ventes.py"""
import urllib.error
from collections import Counter
from datetime import timedelta
import ebay_ventes as e

def cle(t):
    c = e.identifie(t)
    return c and (c["serie"], c["carte_id"], c["edition"], c["societe_gradation"], c["note"], c["etat"])

for titre, attendu in (
        ("Carte Pokémon Ectoplasma 5/62 Holo Fossile Edition 1 Wizards FR NM", ("Fossile", "5/62", "Edition 1", None, None, "NM")),
        ("Ectoplasma holo Fossile ed2 PSA 9", ("Fossile", "5/62", "Unlimited", "PSA", "9", None)),
        ("Ectoplasma Fossile wizards", None),                                   # holo (5) ou rare (20) : ambigu
        ("Ectoplasma obscur 6/105 Neo Destiny", ("Neo Destiny", "6/105", None, None, None, None)),
        ("Pokémon FR - SALAMECHE, Wizards SdB Ed1, Gradé PCA9", ("Set de base", "46/102", "Edition 1", "PCA", "9", None)),
        ("Carte Pokémon Wattouat 58/75 Neo Discovery CGG 9,5 gem-mint FR", ("Neo Discovery", "58/75", None, "CGG", "9.5", None)),
        ("Pokémon JCC Canarticho 83/102 FR Édition 1", None),                    # numéro d'une autre carte
        ("Carte Pokemon Fouinar 35/111 Neo Genesis / LIGHT PLAYED Bon état - FR", ("Neo Genesis", "35/111", None, None, None, "LP")),
        ("Celebi HOLO 03/64 Neo Révélations", ("Neo Revelation", "3/64", None, None, None, None)),
        ("Lot 3 cartes Taupiqueur 47/102 Set de base", None), ("Carte Pokémon US Meowth / Miaouss 62/82 Team Rocket", None),
        ("Dracaufeu 4/102 Set de base en français", ("Set de base", "4/102", None, None, None, None)),
        ("CARTE DRACAUFEU 4/102 EN BON ETAT", ("Set de base", "4/102", None, None, None, "GD")), ("Dracaufeu 4/102 Set de base EN", None),
        ("Carte Pokémon Goupix 68/102", ("Set de base", "68/102", None, None, None, None)),
        ("Énergie Métal 19/111 Neo Genesis", ("Neo Genesis", "19/111", None, None, None, None)), ("Dracaufeu 4/102 carte metal", None),
        ("DODUO - POKEMON - 48/102 - PCA - EDITION 1", ("Set de base", "48/102", "Edition 1", "PCA", None, None)),
        ("Dracaufeu 4/102 PSA Edition 1 note 9", ("Set de base", "4/102", "Edition 1", "PSA", "9", None)),
        ("Dracaufeu 4/102 PCA ed 2", ("Set de base", "4/102", "Unlimited", "PCA", None, None)),
        ("Florizarre 15/102 PCA1 rare premiere edition", ("Set de base", "15/102", "Edition 1", "PCA", "1", None)),
        ("Carte Pokémon Mewtwo 14 Promo Black Star Wizards FR", ("Promo Black Star Wizards", "14/54", None, None, None, None)),
        ("Mew n°9 promo wizards PSA 8", ("Promo Black Star Wizards", "9/54", None, "PSA", "8", None)),
        ("Mew 08/53 Black Star Promo PCA 9", ("Promo Black Star Wizards", "8/54", None, "PCA", "9", None)),
        ("Pikachu Surfeur promo wizards NM", ("Promo Black Star Wizards", "28/54", None, None, None, "NM")),
        ("Pikachu #4 Promo Wizards 2000", ("Promo Black Star Wizards", "4/54", None, None, None, None)),
        ("Mew promo wizards PSA 9", None), ("Mew promo wizards holo", None), ("Wizards Ancient Mew Promo Holo Grade 9", None), ("Pikachu promo wizards", None),      # 8 ou 9 ; 1, 4 ou 26
        ("Mewtwo 3 promo black star wizards", None),                             # numéro jamais sorti en français
        ("Mewtwo promo black star", None), ("Pikachu 28 promo black star SVP", None), ("Mew promo black star 9 2023", None),
        ("Mewtwo 10/102 wizards promo", ("Set de base", "10/102", None, None, None, None)), ("Mewtwo wizards en promo", None),
        ("Peluche Mélofée 70/102 set de base", ("Set de base", "70/102", None, None, None, None)),
        ("2 cartes Pokémon Wizards Edition 1 Set de Base Pikachu Spectrum", None), ("Booster Set de base Dracaufeu", None), ("Celebi brillant 106/105 CC - 30e Anniversaire", None),
        ("Carte Pokemon Spectrum 29/102 ED1 Set De Base Wizards MNT 9", ("Set de base", "29/102", "Edition 1", "MNT", "9", None)),
        ("Arbok Obscur 2/82 + Abo 56/82", None), ("Dracaufeu 4/102 30 ans FR", None), ("Chercheur de Fossiles 110/111 Holo FR 2014", None)):
    assert cle(titre) == attendu, (titre, cle(titre))

for t, ok in (("Rattata 61/102 set de base", False), ("Rattata 61/102 set de base ed 2", False), ("Rattata 61/102 set de base FR 1st", True), ("Rattata 61/102 First Edition", True),
              ("Rattata 61/102 1 ère édition", True), ("Rattata 61/102 1ère génération", False), ("Rattata 61/102 1. Edition", True), ("Rattata 61/102 edit.1", True),
              ("Énergie Feu 98/102 set de base", False), ("Énergie Feu 98/102 set de base ed1", True), ("Énergie Métal 19/111 Neo Genesis", False),
              ("Dracaufeu 4/102 set de base", True), ("Super Suppression d'Énergie 79/102 set de base", True), ("Pikachu 1 promo black star wizards", True),
              ("Cochignon 31/64 Neo Revelation", False), ("Celebi 3/64 Neo Revelation", True)):
    assert bool(e.retenue(t)) == ok, (t, e.identifie(t))

hier, demain = (e.iso(e.now + timedelta(days=j)) for j in (-2, 2))
def etat(contenu): return [{"name": "État de la carte", "values": [{"content": contenu}]}]
def annonce(vendus, **k):
    return {"price": {"value": "20"}, "currentBidPrice": {"value": "12.5"}, "shortDescription": "",
            "estimatedAvailabilities": [{"estimatedAvailabilityStatus": "OUT_OF_STOCK" if vendus else "IN_STOCK", "estimatedSoldQuantity": vendus}], **k}
suivie = dict(id="1", titre="Ectoplasma 5/62", societe_gradation=None, note=None, etat=None, montant=5.0, nb_offres=0, date_fin=None, statut="suivie")
def ferme(it):
    x = e.cloture(suivie, it)
    return x["statut"], x["montant"]
assert ferme(annonce(1, bidCount=3, endedTime=hier)) == ("vendue", 12.5)
assert ferme(annonce(1)) == ("vendue", 20)                                       # achat immédiat : prix affiché
assert ferme(annonce(0, itemEndDate=hier)) == ("invendue", 5)
assert ferme(annonce(0, itemEndDate=hier, bidCount=2, reservePriceMet=False)) == ("invendue", 5)
assert ferme(annonce(0, itemEndDate=e.iso(e.now - timedelta(hours=1)), bidCount=2)) == ("suivie", 5)  # vente pas encore enregistrée
assert ferme(annonce(0, itemEndDate=demain)) == ferme(annonce(0)) == ("suivie", 5)  # toujours en ligne
assert ferme(None) == ("perdue", 5)                                             # jamais compté comme une vente
assert ferme(annonce(1, localizedAspects=[{"name": "Langue", "value": "Anglais"}]))[0] == "ecartee"

p = lambda n: {"imageUrl": f"https://i/{n}.jpg"}
assert e.cloture(suivie, annonce(1, image=p(1), additionalImages=[p(2), p(3)]))["photos"] == [f"https://i/{n}.jpg" for n in (1, 2, 3)]
assert e.cloture(suivie, annonce(1))["photos"] == [] and "photos" not in e.cloture(suivie, annonce(0))

lp = etat("Lightly Played/Excellent (légers défauts)")
infere = lambda **k: (lambda x: (x["etat"], x["etat_source"]))(e.cloture({**suivie, "titre": k.pop("titre", suivie["titre"])}, annonce(1, **k)))
assert infere(titre="Ectoplasma 5/62 NM", shortDescription="bon état", conditionDescriptors=lp) == ("NM", "titre")
assert infere(shortDescription="Carte en très bon état", conditionDescriptors=lp) == ("TBE", "description")
assert infere(shortDescription="Voir photos, EX et V acceptés", conditionDescriptors=lp) == ("EX", "eBay")
assert infere() == (None, None)
g = e.cloture(suivie, annonce(1, conditionDescriptors=[{"name": "Société de gradation professionnelle", "values": [{"content": "Professional Card Authenticator (PCA)"}]},
                                                       {"name": "Note", "values": [{"content": "9.5"}]}]))
assert (g["societe_gradation"], g["note"], g["etat"]) == ("PCA", "9.5", None)

res = {"itemId": "a", "title": "Ectoplasma 5/62 Fossile", "buyingOptions": ["FIXED_PRICE", "BEST_OFFER"], "itemWebUrl": "https://e/itm/1?x=1",
       "price": {"value": "20"}, "itemLocation": {"country": "FR"}}
l = e.ligne(res)
assert (l["type_vente"], l["montant"], l["offre_possible"], l["date_fin"], l["url"]) == ("DIRECT", 20, True, None, "https://e/itm/1")
assert e.ligne({**res, "itemLocation": {"country": "GB"}}) is None and e.ligne({**res, "itemLocation": {"country": "DE"}, "title": res["title"] + " FR"})

def faux_ebay(tok, chemin):
    if "/1" in chemin:
        return annonce(1)
    raise urllib.error.HTTPError("", 404 if "/2" in chemin else 429, "", {}, None)
e.ebay = lambda tok, chemin: {"rateLimits": [{"resources": [{"name": "buy.browse", "rates": [{"remaining": 4320}]}]}]}
assert e.quota("t") == 4320
def compteur_a_0(refus):
    def f(tok, chemin):
        if "rate_limit" in chemin:
            return {"rateLimits": [{"resources": [{"name": "buy.browse", "rates": [{"remaining": 0}]}]}]}
        if refus:
            raise urllib.error.HTTPError("", 429, "", {}, None)
        return {}
    return f
e.ebay = compteur_a_0(False); assert e.quota("t") == 5000  # compteur bloqué, mais eBay répond : passage complet
e.ebay = compteur_a_0(True); assert e.quota("t") == 0
e.ebay = faux_ebay
bilan = Counter()
r = e.relire("t", [suivie, {**suivie, "id": "2"}, {**suivie, "id": "3"}], bilan)
assert {x["id"]: x["statut"] for x in r} == {"1": "vendue", "2": "perdue"} and bilan["erreurs"] == 1  # 3 : relue la prochaine fois
appels = []
def pages(tok, chemin):
    appels.append(chemin); return {"total": 250, "itemSummaries": [res]}
e.ebay = pages
assert len(e.cherche("t", {"q": "x", "filter": "f"})) == 2 and "offset=200" in appels[1]
q = [x["q"] for x in e.recherches()]
assert "Mewtwo promo wizards" in q and "Mewtwo 14/54" not in q and "Dracaufeu 4/102" in q and not any("_" in x for x in q) and len(q) < e.RELEVE
print("ok")
