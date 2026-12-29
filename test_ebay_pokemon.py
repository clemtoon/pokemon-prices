import ebay_pokemon as e

annonce = lambda i, prix, **k: {"itemId": i, "title": "Pikachu édition 1 set de base", "itemWebUrl": "", "price": {"value": prix}, **k}
fin = {"itemEndDate": "2026-12-30T20:00:00.000Z"}
ENCHERES = [annonce("a", "99", currentBidPrice={"value": "14.99"}, **fin), annonce("b", "1", currentBidPrice={"value": "15.01"}, **fin),
            annonce("holo", "2", **fin, title="Dracaufeu holo set de base")]
DIRECTS = [annonce("c", "15"), annonce("d", "20"), annonce("e", "5", title="Dracaufeu holo set de base")]
e.search = lambda tok, q, filtre, tri: ENCHERES if "AUCTION" in filtre else DIRECTS

encheres, directs = e.collecte("")
assert [x["id"] for x in encheres] == ["b", "holo"]  # c'est l'enchère actuelle qui compte, sauf holos et rares
assert [x["id"] for x in directs] == ["d"]
for titre, ok in (("Ectoplasma rare fossile 20/62", True), ("Mewtwo holographique", True), ("Pikachu non holo édition 1", False),
                  ("Pikachu commune rare", False), ("Lot 20 cartes wizards rares", False), ("Salamèche édition 1", False)):
    assert e.belle_carte(titre) == ok, titre
print("ok")
