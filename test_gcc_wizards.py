"""python3 test_gcc_wizards.py"""
import statistics
import gcc_wizards as g

v = [dict(montant=500, note="6"), dict(montant=900, note="9"), dict(montant=50, note="A"), dict(montant=1, note=None)]
prix = g.comparables(v, 7.0)                      # Dracaufeu CCC 7 contre une vente PSA 6
assert g.comparables([dict(montant=2, note="10+")], 10.0) == [2]
assert prix == [500]
assert 400 <= g.SEUIL * statistics.median(prix)   # 400 € = bonne affaire
print("ok")
