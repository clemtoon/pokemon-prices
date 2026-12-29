"""Sonde temporaire, lecture seule : que renvoie eBay sur des annonces terminées ?"""
import json, urllib.error, urllib.parse, urllib.request
from collections import Counter
from datetime import timedelta
from ebay_pokemon import iso, now, token
IDS = {"enchere": ["336953167738", "407447507309", "377752187516", "377752191418", "377752198627", "128262742609", "128262743560", "128262760420", "860252239352", "860252429639", "880225597477", "880225598759", "920274480373", "920274480536", "920274480645", "920274481465", "960331757818", "147736809848", "880221965376", "147736976765", "336958949384", "336958952983", "147737010716", "128261157582"], "direct": ["168951439924", "168951434254", "366907913913", "336965594440", "960355222840", "147745754555", "366907867181", "336964758663", "860268289062", "860269434750", "147745760254", "287820494864", "860269433667", "147745759090", "801089269541", "287819374273", "900202419850", "900202420017", "860269441706", "900202419913", "900202419879", "820531558562", "860269445429", "206793787054", "287820503706", "366907919864", "900202419910", "900202422090", "366907486817", "860270321143", "900202426802", "900202419872", "900202422086", "336964351913", "801087857521", "237277808806", "960352105630", "377766381351", "920293520495", "377766053193", "377766021414", "801086092849", "801085051009", "377766413797", "377766378747", "880223054060", "377766371588", "407458332406", "128270255022", "407458743689", "198894227603", "147744799784", "198892782791", "407458391546", "920281663977", "147745146752", "147745147411", "147745132397", "147745144948", "147745138261", "147745135907", "198892319130", "147745146255", "147745136016", "198892385334", "198892782939", "147745146958", "147745146846", "147745146962", "147745133270"]}
tok = token()
def get(chemin):
    r = urllib.request.Request("https://api.ebay.com/buy/browse/v1/" + chemin, headers={"Authorization": f"Bearer {tok}", "X-EBAY-C-MARKETPLACE-ID": "EBAY_FR"})
    try:
        return json.load(urllib.request.urlopen(r, timeout=25))
    except urllib.error.HTTPError as e:
        return {"erreur": e.code, "corps": e.read().decode()[:300]}
CHAMPS = ("title", "price", "currentBidPrice", "bidCount", "uniqueBidderCount", "reservePriceMet", "itemEndDate", "buyingOptions", "estimatedAvailabilities", "condition", "conditionDescriptors", "conditionDescription", "shortDescription", "erreur", "corps")
for genre, ids in IDS.items():
    res = [get("item/" + urllib.parse.quote(f"v1|{i}|0", safe="")) for i in ids]
    def cas(x):
        d = (x.get("estimatedAvailabilities") or [{}])[0]
        return str((x.get("erreur"), (x.get("itemEndDate") or "~") < iso(now), d.get("estimatedAvailabilityStatus"), d.get("estimatedSoldQuantity"), bool(x.get("bidCount"))))
    print("==", genre, "(erreur, finie, dispo, vendus, offres)", dict(Counter(map(cas, res))))
    vus = set()
    for x in res:
        if cas(x) not in vus:
            vus.add(cas(x)); print(json.dumps({k: x[k] for k in CHAMPS if k in x}, ensure_ascii=False)[:1500]); print("cles", sorted(x))
def cherche(filtre, **p):
    d = get("item_summary/search?" + urllib.parse.urlencode({"q": "pokemon dracaufeu", "filter": filtre, "sort": "endingSoonest", "limit": 200, **p}))
    l = d.get("itemSummaries", []); f = sorted(x.get("itemEndDate", "~") for x in l)
    print(filtre, p, "| total", d.get("total"), "| recus", len(l), "| fins", f[:1], f[-1:], d.get("warnings"), d.get("erreur"), d.get("corps"))
    return l
fin = iso(now + timedelta(hours=48))
A = "buyingOptions:{AUCTION}"
l = cherche(A); cherche(A, offset=200); cherche(A, category_ids="183454")
cherche(f"{A},itemEndDate:[{iso(now)}..{fin}]"); cherche(f"{A},itemEndDate:[..{fin}]"); cherche(f"{A},itemEndDate:[..{fin.replace('.000', '')}]")
print(json.dumps(l[0], ensure_ascii=False)[:2500] if l else "rien")
