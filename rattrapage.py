"""Rattrapage ponctuel : ajoute leurs photos aux ventes eBay enregistrées avant la colonne `photos`."""
import urllib.parse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import ebay_ventes as e

tok = e.token()
ventes = e.tout("select=id&statut=in.(vendue,ignoree)&photos=is.null")

def une(v):
    i = urllib.parse.quote(v["id"], safe="")
    try:
        photos = e.photos(e.ebay(tok, "item/" + i))
    except OSError as x:
        return f"eBay : {getattr(x, 'code', 'réseau')}"
    if photos:  # la base n'accepte que les photos, le reste de la vente ne bouge pas
        e.supabase("PATCH", f"?id=eq.{i}", {"photos": photos}, e.EBAY)
    return f"{len(photos)} photos"

with ThreadPoolExecutor(4) as ex:
    print(len(ventes), "ventes relues", Counter(ex.map(une, ventes)))
