from datetime import datetime, timezone
import ebay_pokemon as e, gcc_wizards as g

x = dict(url="https://x.fr/?a=1&b=2", img="https://x.fr/i.jpg", titre='Dracaufeu <script>"holo"', prix=16.5, offres=3, lot=False, fin=datetime(2026, 12, 30, 20, tzinfo=timezone.utc))
mail = e.page([x], [])
assert "<script>" not in mail and "&lt;script&gt;" in mail  # le titre vient du vendeur
assert "16,50 €" in mail and "Fin 30/12 21:00 · 3 offres" in mail
assert "Achats immédiats (" not in mail and "affichées sur" not in mail  # pas de titre sans annonce

y = dict(url="", img="", titre="Mewtwo", prix=60, offres=1, lang="🇫🇷", note="PSA 8", fin="30/12 21:00", h=20, n=4, med=100, deal=True)
mail = g.page([y, {**y, "titre": "Lugia", "med": None, "deal": False}])
assert "-40 %" in mail and "1 bonne affaire<" in mail and "Pas assez de ventes" in mail
assert "2 enchères à" in mail and "1 offre ·" in mail and "(4 ventes," in mail
assert "1 enchère à" in e.page([x], []) and "0 achat immédiat en" in e.page([x], []) and "2 achats immédiats en" in e.page([], [{**x, "fin": None}] * 2)
assert "terminent : 40 affichées sur 41" in e.page([x] * 41, [])
print("ok")
