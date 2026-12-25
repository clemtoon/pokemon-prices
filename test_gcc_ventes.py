"""python3 test_gcc_ventes.py"""
import gcc_ventes as g

def vente(i, sold, fin="2026-01-01T00:00:00.000Z"):
    return dict(id=i, soldAt=sold, endTime=fin, priceInCents=6050, sellingType="MONTHLY", item=dict(id="x", title="PSA 9 Rondoudou", grade="9",
                gradingCompany="PSA", collectible=dict(character=dict(name="Dresseur"), reference="#54/64", set="Jungle")))

pages = {None: ([vente("a", "2026-03-02"), vente("b", "2026-03-01")], "p2"), "p2": ([vente("b", "2026-03-01"), vente("c", "2026-02-01")], "p3"),
         "p3": ([vente("d", None)], None)}
appels = []
def faux_get(path, cursor=None, **q):
    appels.append(cursor)
    return {"results": pages[cursor][0], "info": {"nextCursor": pages[cursor][1]}}
g.get = faux_get

tout = g.ventes(None)
assert [x["id"] for x in tout] == ["a", "b", "c", "d"]                     # pages chevauchantes dédoublonnées
assert tout[3]["date_vente"] == "2026-01-01T00:00:00.000Z"                # sans soldAt : fin d'enchère
assert (tout[0]["carte_id"], tout[0]["montant"], tout[0]["carte"]) == ("54/64", 60.5, "Rondoudou")
appels.clear(); g.ventes("2026-02-15"); assert appels == [None, "p2"]     # incrémental : s'arrête après la date
print("ok")
