import csv, json, glob, os, math
from collections import defaultdict

PRICES_PATH = "data/prices.csv"
RECIPE_GLOBS = ["data/recept/*.json"]  # justera om du har fler mappar
SUSPICIOUS_PRICE_LOW = 1.0
SUSPICIOUS_PRICE_HIGH = 1000.0

def load_prices():
    prices = {}
    rows = []
    with open(PRICES_PATH, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        for row in r:
            ing = (row.get("ingredient") or "").strip()
            unit = (row.get("unit") or "").strip().lower()
            cur = (row.get("currency") or "SEK").strip()
            try:
                p = float(row.get("price_per_unit"))
            except:
                p = None
            rows.append((ing, unit, p, cur, row.get("updated_at","")))
            if ing:
                prices[ing] = {"unit": unit, "price": p, "currency": cur, "updated_at": row.get("updated_at","")}
    return prices, rows

def read_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def get_ing_key(ing):
    return ing.get("ingredient") or ing.get("key") or ing.get("name")

def get_qty_unit(ing):
    qty = ing.get("qty")
    if qty is None: qty = ing.get("amount")
    if qty is None: qty = ing.get("quantity")
    unit = ing.get("unit")
    return qty, unit

def recipe_files():
    files = []
    for pat in RECIPE_GLOBS:
        files.extend(glob.glob(pat))
    return sorted(set(files))

def expand_base_refs(ingredients, base_dir="data/recept", seen=None):
    """
    En enkel expansion: om en ingrediens pekar på en basfil via 'ref' eller liknande
    kan du behöva anpassa detta beroende på din receptmodell.
    Just nu returnerar vi ingredienserna som de står i filen.
    """
    return ingredients

def audit():
    prices, price_rows = load_prices()

    # 1) PRISLISTA-KONTROLL
    print("\n=== A) PRISLISTA – KONTROLL ===")
    dup = defaultdict(int)
    for ing, unit, p, cur, upd in price_rows:
        dup[ing] += 1

    dups = [k for k,v in dup.items() if k and v > 1]
    if dups:
        print("⚠️ Dubbletter i prices.csv:")
        for k in dups:
            print(f" - {k} ({dup[k]} rader)")
    else:
        print("✅ Inga dubbletter i prices.csv (per ingredient-nyckel).")

    odd_units = [(ing, unit, p) for ing,unit,p,_,_ in price_rows if unit not in ("kg","l")]
    if odd_units:
        print("⚠️ Konstiga enheter (inte kg eller l):")
        for ing, unit, p in odd_units:
            print(f" - {ing}: unit={unit}, pris={p}")
    else:
        print("✅ Alla priser har unit=kg eller unit=l (som angivet).")

    suspicious = [(ing, unit, p) for ing,unit,p,_,_ in price_rows if p is not None and (p < SUSPICIOUS_PRICE_LOW or p > SUSPICIOUS_PRICE_HIGH)]
    if suspicious:
        print("⚠️ Orimliga priser (under 1 eller över 1000):")
        for ing, unit, p in suspicious:
            print(f" - {ing}: {p} per {unit}")
    else:
        print("✅ Inga uppenbart orimliga priser (<1 eller >1000).")

    # 2) RECEPT VS PRISLISTA
    print("\n=== B) RECEPT → PRISLISTA (matchning) ===")
    files = recipe_files()
    if not files:
        print("❌ Hittade inga receptfiler i data/recept/.")
        return

    all_recipe_keys = set()
    missing = set()

    for fp in files:
        data = read_json(fp)
        ings = data.get("ingredients", [])
        ings = expand_base_refs(ings)

        for ing in ings:
            if not isinstance(ing, dict):
                continue
            k = get_ing_key(ing)
            if not k: 
                continue
            k = str(k).strip()
            all_recipe_keys.add(k)
            if k not in prices:
                missing.add(k)

    if missing:
        print("⚠️ Saknade råvarupriser för nycklar som finns i recepten:")
        for k in sorted(missing):
            print(f" - {k}")
    else:
        print("✅ Alla ingrediensnycklar i recepten finns i prices.csv.")

    # 3) UTSKRIFT: PRISLISTA (för mänsklig kontroll)
    print("\n=== C) FULL PRISLISTA (som systemet läser) ===")
    for ing in sorted(prices.keys(), key=lambda x: x.lower()):
        p = prices[ing]["price"]
        unit = prices[ing]["unit"]
        print(f"{ing:35s}  {p:>8}  per {unit}")

    # 4) (Valfritt) Lista vilka priser som används per pizza (utan expansion)
    print("\n=== D) PIZZA-FÖR-PIZZA: ingredienser som kräver pris ===")
    for fp in files:
        data = read_json(fp)
        name = data.get("name") or os.path.basename(fp)
        ings = data.get("ingredients", [])
        keys = []
        for ing in ings:
            if not isinstance(ing, dict): 
                continue
            k = get_ing_key(ing)
            if k:
                keys.append(str(k).strip())
        print(f"\n- {name}")
        for k in keys:
            if k in prices:
                print(f"   ✅ {k} = {prices[k]['price']} / {prices[k]['unit']}")
            else:
                print(f"   ❌ {k} saknas i prices.csv")

    print("\nKLART.")

if __name__ == "__main__":
    audit()
