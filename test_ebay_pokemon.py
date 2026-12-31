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
for t, ok in (("Lot 50 cartes pokemon wizards communes peu communes", True), ("Dracaufeu holo set de base français", True),
              ("Pikachu commune set de base", False), ("Rattata 61/102 set de base", False), ("Rattata 61/102 ED1", True), ("Rattata rare 61/102 set de base", False),
              ("Énergie feu 98/102 set de base", False), ("Énergie feu 98/102 set de base 1st", True), ("Super suppression d'énergie 79/102 set de base", True),
              ("Cochignon 30/64 Neo Revelation", True), ("Rattata 61/102 + Dracaufeu 4/102 set de base", True), ("Lot Rattata 61/102 set de base", True), ("Lot cartes pokemon proxy custom", False), ("Carte Pokémon 1ère édition Mew", True),
              ("Lot cartes pokemon japonais", False),
              ("Dracaufeu holo 4/102 set de base", True), ("Mewtwo set de base", True), ("Artikodin fossile", True), ("Lugia neo genesis", True),
              ("Carte pokemon dracaufeu", False), ("Lot cartes pokemon", True), ("Dracaufeu holo 006/197 Flammes obsidiennes", False), ("Dardargnan rare 17/102", True), ("Pikachu rare 58/102", False), ("Lot cartes Flammes Fantasmagoriques", False), ("Display Nuit Noire holo", False), ("Lot cartes Écarlate et Violet", False), ("Dracaufeu holo set de base", True),
              ("Énergie feu holo rare wizards", False), ("Lot 100 cartes énergie pokemon wizards", True),
              ("Ectoplasma obscur holo 6/105 Neo Destiny", True), ("Dracaufeu holo 4/102 set de base EX", True), ("Mewtwo ex holo", False),
              ("Carte Pokémon Goupix rare set de base", True), ("Carte Pokémon GO Mewtwo holo", False),
              ("Dracaufeu holo set de base italien", False), ("Dracaufeu holo set de base EN", False), ("Dracaufeu holo set de base en bon état", True),
              ("Spectrum 29/102 set de base MNT 9", False), ("Dracaufeu holo set de base CCC 8", False), ("Dracaufeu holo set de base MNT", True),
              ("Booster vide Gym Challenge", False), ("Booster Fossile edition 1 FR scellé", True), ("Display set de base", False), ("Lot 20 cartes set de base Wizards FR/EN Goupix", True), ("Tauros jungle édition 1 FR il y a 30 ans", True), ("Peluche Pikachu Fossile", False),
              ("Dracaufeu 40/165 Expedition", True), ("Mewtwo 150/165 expédition rapide holo", False), ("Dracaufeu holo 199/165", False),
              ("Dracaufeu holo set de base 30e anniversaire", False)):
    assert e.garde(t) == ok, t
assert e.garde("Dracaufeu holo 4/102 set de base", "Envoi sous 24/48h") and not e.garde("Dracaufeu holo set de base", "numéro 006/197")
print("ok")
