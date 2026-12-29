import ebay_pokemon as e

annonce = lambda i, prix, **k: {"itemId": i, "title": "Dracaufeu holo set de base", "itemWebUrl": "", "price": {"value": prix}, **k}
fin = {"itemEndDate": "2026-12-30T20:00:00.000Z"}
ENCHERES = [annonce("a", "99", currentBidPrice={"value": "14.99"}, **fin), annonce("b", "1", currentBidPrice={"value": "15.01"}, **fin)]
DIRECTS = [annonce("c", "15"), annonce("d", "20")]
e.search = lambda tok, q, filtre, tri: ENCHERES if "AUCTION" in filtre else DIRECTS

encheres, directs = e.collecte("")
assert [x["id"] for x in encheres] == ["b"]  # c'est l'enchère actuelle qui compte
assert [x["id"] for x in directs] == ["d"]
print("ok")
