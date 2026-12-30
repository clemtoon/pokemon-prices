"""python3 test_gcc_wizards.py"""
import io, statistics, urllib.error, urllib.parse
import gcc_wizards as g

v = [dict(montant=500, note="6"), dict(montant=900, note="9"), dict(montant=50, note="A"), dict(montant=1, note=None)]
prix = g.comparables(v, 7.0)                      # Dracaufeu CCC 7 contre une vente PSA 6
assert g.comparables([dict(montant=2, note="10+")], 10.0) == [2]
assert prix == [500]
assert 400 <= g.SEUIL * statistics.median(prix)   # 400 € = bonne affaire

urls = []
def ouvre(req, timeout):
    urls.append(urllib.parse.unquote_plus(req.full_url)); return io.StringIO("[]")
g.urllib.request.urlopen = ouvre
lot = lambda **c: dict(item=dict(grade="9", collectible=dict(set="Expedition", reference="#36/165", language="French", **c)))
g.ventes(lot(variety="Reverse")); g.ventes(lot())
assert "variante=eq.Reverse" in urls[0] and "variante=is.null" in urls[1]  # Reverse et normale : deux cotes
assert g.ventes(lot() | dict(item=dict(grade="9", collectible=dict(set="Leaders' Stadium", reference="—", language="Japanese")))) == [] and len(urls) == 2

g.time.sleep = lambda s: None
erreurs = [TimeoutError(), urllib.error.HTTPError("", 503, "", {}, None)]
def coupe(req, timeout):
    if erreurs: raise erreurs.pop()
    return io.StringIO('{"ok": 1}')
g.urllib.request.urlopen = coupe
assert g.get("/x") == {"ok": 1}          # une coupure n'annule pas le mail
erreurs = [None, urllib.error.HTTPError("", 404, "", {}, None)]
try: g.get("/x"); assert False
except urllib.error.HTTPError: assert len(erreurs) == 1  # un vrai refus n'est pas retenté
print("ok")
