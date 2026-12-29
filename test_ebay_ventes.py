"""python3 test_ebay_ventes.py"""
import io, json, urllib.error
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
        ("Dracaufeu 4/102 30 ans FR", None), ("Chercheur de Fossiles 110/111 Holo FR 2014", None)):
    assert cle(titre) == attendu, (titre, cle(titre))

def ferme(rep):
    def faux(r, timeout):
        assert "v1%7C1%7C0" in r.full_url
        if rep is None:
            raise urllib.error.HTTPError(r.full_url, 404, "", {}, None)
        return io.BytesIO(json.dumps(rep).encode())
    e.urllib.request.urlopen = faux
    x = e.cloture("t", {"id": "v1|1|0", "montant": 5.0, "nb_offres": 1, "statut": "suivie"})
    return x["statut"], x["montant"]
prix = {"currentBidPrice": {"value": "12.50"}}
assert ferme({**prix, "bidCount": 3}) == ("vendue", 12.5)
assert ferme({**prix, "bidCount": 0}) == ("invendue", 12.5)
assert ferme({**prix, "bidCount": 3, "reservePriceMet": False}) == ("invendue", 12.5)
assert ferme(None) == ("perdue", 5.0)                                           # jamais compté comme une vente

annonce = {"itemId": "v1|1|0", "title": "Ectoplasma 5/62 Fossile", "itemEndDate": "2026-01-01T00:00:00.000Z", "itemWebUrl": "https://e/itm/1?x=1", **prix}
e.search = lambda *a: [annonce, {**annonce, "itemId": "2", "title": "Lot de cartes"}]
(l,) = e.collecte("t")                                                          # dédoublonnée entre les recherches
assert (l["montant"], l["port"], l["nb_offres"], l["url"]) == (12.5, None, 0, "https://e/itm/1")
print("ok")
