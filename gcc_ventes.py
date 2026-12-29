#!/usr/bin/env python3
"""Ventes conclues sur GCC (cartes Wizards FR/EN/JP + Original Era) -> table Supabase gcc_ventes.

1er passage : tout l'historique ; ensuite : les ventes depuis la dernière connue, moins 7 jours de marge.
Env : SUPABASE_KEY (clé secrète, jamais la publishable). Sans elle : écrit ventes.json au lieu d'envoyer.
"""
import json, os, urllib.error, urllib.request
from datetime import datetime, timedelta

from gcc_wizards import get

TABLE = "https://kgxxqzmpqseaukqybikt.supabase.co/rest/v1/gcc_ventes"
# identifiants GCC, lus dans /on-sale-items/field-filters?status=SOLD
FILTRE = json.dumps({
    "type": {"in": ["c6605589-6ab2-45c3-aa11-01520619c265"]},        # CARDS
    "extension": {"in": ["f7fec733-e254-4d0e-9176-f65705acba08", "4c638b11-f9c7-4271-b283-c39c937c66dc",  # Wizards (2 entrées)
                         "2047b6e6-545b-4677-ba8f-adb200d2d0ce"]},   # Original Era (vintage japonais)
    "language": {"in": ["4a15746e-c672-4f98-a415-65a5260f03ad", "749f3f56-b53f-458d-b644-2b0668a31ec7",   # FR, EN
                        "dc32901f-9398-4596-a4c4-a928fba08f9d"]},    # JP
})

def supabase(methode, params, corps=None, table=TABLE):
    cle = os.environ["SUPABASE_KEY"].strip()
    r = urllib.request.Request(table + params, method=methode, data=json.dumps(corps).encode() if corps else None,
        headers={"apikey": cle, "Authorization": f"Bearer {cle}", "Content-Type": "application/json",
                 "Prefer": "resolution=merge-duplicates,return=minimal"})
    try:
        with urllib.request.urlopen(r, timeout=60) as rep:
            return json.loads(rep.read() or "null")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Supabase refuse ({e.code}) : {e.read().decode()[:300]}")

def ligne(r):
    it, c = r["item"], r["item"]["collectible"]
    # nom pris dans le titre ("PCA 9 Energie Psy") : le champ character vaut "Dresseur" pour toutes les énergies et dresseurs
    return dict(id=r["id"], carte=it["title"].removeprefix(f'{it.get("gradingCompany")} {it.get("grade")} '), carte_id=(c.get("reference") or "").lstrip("#") or None,
                serie=c.get("set"), extension=c.get("extension"), langue=c.get("language"), annee=c.get("yearOfDistribution"),
                edition=c.get("edition"), rarete=c.get("rarity"), variante=" ".join(filter(None, (c.get("variety"), c.get("attribute")))) or None,
                societe_gradation=it.get("gradingCompany"), note=it.get("grade"), note_details=it.get("gradeDetails"),
                num_certificat=it.get("serialNumber"), population=it.get("population"),
                date_vente=r["soldAt"] or r["endTime"],  # soldAt parfois vide : fin de l'enchère
                fin_enchere=r.get("endTime"), montant=r["priceInCents"] / 100, type_vente=r["sellingType"],
                nb_offres=r.get("bidsNumber"), item_id=it["id"], url=f'https://gradedcardcenter.com/item/{r["id"]}',
                image_url=f'https://cdn.gradedcardcenter.com/image/width=300,fit=contain,format=jpeg,quality=80/{it["rectoImageKey"]}' if it.get("rectoImageKey") else None)

def ventes(depuis):
    """De la plus récente à la plus ancienne, jusqu'à `depuis` (ISO) ou la fin de l'historique."""
    par_id, cur = {}, None
    while True:
        d = get("/on-sale-items", status="SOLD", sortType="SOLD_LAST", limit=50, fields=FILTRE, **({"cursor": cur} if cur else {}))
        par_id.update((r["id"], ligne(r)) for r in d["results"])
        cur = d["info"].get("nextCursor")
        if not cur or not d["results"] or (depuis and (d["results"][-1]["soldAt"] or "") < depuis):
            return list(par_id.values())

def main():
    cle = os.environ.get("SUPABASE_KEY")
    if not cle and os.environ.get("GITHUB_ACTIONS"):
        raise SystemExit("Secret SUPABASE_KEY absent : Settings > Secrets and variables > Actions")
    derniere = supabase("GET", "?select=date_vente&order=date_vente.desc&limit=1") if cle else []
    depuis = (datetime.fromisoformat(derniere[0]["date_vente"]) - timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%S") if derniere else None
    # plus anciennes d'abord : si l'envoi s'interrompt, le passage suivant reprend sans laisser de trou
    rows = sorted(ventes(depuis), key=lambda x: x["date_vente"])
    if not cle:
        json.dump(rows, open("ventes.json", "w"), ensure_ascii=False)
    for i in range(0, len(rows) if cle else 0, 500):
        supabase("POST", "?on_conflict=id", rows[i:i + 500])
    print(f'{len(rows)} ventes {"envoyées" if cle else "dans ventes.json"} (depuis {depuis or "le début"})')

if __name__ == "__main__":
    main()
