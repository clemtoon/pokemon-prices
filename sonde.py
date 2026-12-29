"""Sonde temporaire, lecture seule : volume des achats immédiats, champs des cartes gradées."""
import json, random, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from ebay_pokemon import token
from ebay_ventes import SERIES, identifie
tok = token()
def get(chemin):
    r = urllib.request.Request("https://api.ebay.com/" + chemin, headers={"Authorization": f"Bearer {tok}", "X-EBAY-C-MARKETPLACE-ID": "EBAY_FR"})
    return json.load(urllib.request.urlopen(r, timeout=25))
def cherche(q, options, **p):
    return get("buy/browse/v1/item_summary/search?" + urllib.parse.urlencode({"q": q, "filter": f"buyingOptions:{{{options}}},priceCurrency:EUR,deliveryCountry:FR", "limit": 200, **p}))
cartes = [(s, n, nom, d["total"]) for s, d in SERIES.items() for n, nom in d["cartes"].items()]
random.seed(1); ech = random.sample(cartes, 80)
with ThreadPoolExecutor(4) as ex:
    res = list(ex.map(lambda c: cherche(f"{c[2]} {c[1]}/{c[3]}", "FIXED_PRICE", category_ids="183454"), ech))
print("== directs : total", sum(r.get("total", 0) for r in res), "max", max(r.get("total", 0) for r in res), "pages", sum(-(-r.get("total", 0) // 200) or 1 for r in res), "pour", len(ech))
items = {i["itemId"]: i for r in res for i in r.get("itemSummaries", [])}
ok = [i for i in items.values() if identifie(i["title"])]
print("uniques", len(items), "reconnues", len(ok), Counter(i["itemLocation"].get("country") for i in ok).most_common(12), Counter("+".join(i["buyingOptions"]) for i in ok))
for i in random.sample([i for i in ok if i["itemLocation"].get("country") != "FR"], 14): print(i["itemLocation"]["country"], i["title"])
print("...FR"); [print(i["title"]) for i in random.sample([i for i in ok if i["itemLocation"].get("country") == "FR"], 14)]
for i in [i for i in ok if i.get("conditionId") == "2750"][:3] + ok[:3]:
    d = get("buy/browse/v1/item/" + urllib.parse.quote(i["itemId"], safe=""))
    print(json.dumps({k: d.get(k) for k in ("title", "condition", "conditionDescriptors", "localizedAspects", "endedTime")}, ensure_ascii=False)[:1500])
v = get("buy/browse/v1/item/" + urllib.parse.quote("v1|407458391546|0", safe="")); print("endedTime", v.get("endedTime"), v.get("itemEndDate"))
try: print(json.dumps(get("developer/analytics/v1_beta/rate_limit/?api_name=browse&api_context=buy"))[:900])
except Exception as e: print("quota", e)
