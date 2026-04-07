import csv
import glob
import json
import os
import re
from collections import defaultdict

PRICES_PATH = "data/prices.csv"
RECIPE_GLOBS = ["data/recept/*.json", "recept/*.json"]  # kollar båda om ni har kvar äldre struktur

EXPECTED = {
    "olivolja_biodynamisk_demeter_kg": 204.31,
    "rapsolja_kg": 74.78,
}

def load_prices(path):
    if not os.path.exists(path):
        raise FileNotFoundError(f"Hittar inte {path}.")
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            r["ingredient"] = (r.get("ingredient") or "").strip()
            r["unit"] = (r.get("unit") or "").strip()
            r["currency"] = (r.get("currency") or "").strip()
            try:
                r["price_per_unit"] = float(r.get("price_per_unit"))
            except Exception:
                r["price_per_unit"] = None
            rows.append(r)
    return rows

def load_recipes():
    files = []
    for pat in RECIPE_GLOBS:
        files.extend(glob.glob(pat))
    files = sorted(set(files))
    recipes = []
    for fp in files:
        try:
            with open(fp, "r", encoding="utf-8") as f:
                data = json.load(f)
            recipes.append((fp, data))
        except Exception as e:
            print(f"⚠️ Kunde inte läsa {fp}: {e}")
    return recipes

def extract_ingredient_keys(recipe_json):
    keys = []
    for ing in recipe_json.get("ingredients", []):
        k = ing.get("ingredient") or ing.get("key") or ing.get("name")
        if k:
            keys.append(str(k).strip())
    return keys

def approx_equal(a, b, tol=0.02):  # 2 öre tolerans
    return abs(a - b) <= tol

def main():
    prices = load_prices(PRICES_PATH)
    by_key = {r["ingredient"]: r for r in prices if r["ingredient"]}

    print("\n=== 1) Kontroll av oljor i prices.csv ===")
    ok = True
    for k, expected_price in EXPECTED.items():
        r = by_key.get(k)
        if not r:
            ok = False
            print(f"❌ Saknas i prices.csv: {k}")
            continue
        if r["unit"].lower() != "kg":
            ok = False
            print(f"❌ FEL enhet för {k}: {r['unit']} (ska vara kg)")
        if r["price_per_unit"] is None:
            ok = False
            print(f"❌ Saknar pris för {k}")
        elif not approx_equal(r["price_per_unit"], expected_price):
            ok = False
            print(f"❌ FEL pris för {k}: {r['price_per_unit']} (ska vara {expected_price})")
        else:
            print(f"✅ {k}: unit=kg, pris={r['price_per_unit']} (OK)")
    if ok:
        print("✅ Oljepriserna i prices.csv är korrekta.\n")
    else:
        print("⚠️ Oljepriserna i prices.csv behöver åtgärdas.\n")

    print("=== 2) Flagga liter-enheter / liter-nycklar i prices.csv ===")
    liter_rows = [r for r in prices if r["unit"].lower() == "l" or r["ingredient"].lower().endswith("_l")]
    if liter_rows:
        print("⚠️ Hittade poster med liter (risk för fel om recepten är i vikt):")
        for r in liter_rows:
            print(f" - {r['ingredient']} (unit={r['unit']}, pris={r['price_per_unit']})")
    else:
        print("✅ Inga literposter hittades i prices.csv.")

    print("\n=== 3) Kontroll av recept: vilka som använder oljorna ===")
    recipes = load_recipes()
    usage = defaultdict(list)

    for fp, data in recipes:
        keys = extract_ingredient_keys(data)
        for k in EXPECTED.keys():
            if k in keys:
                usage[k].append(fp)

        # extra: flagga om någon råkar använda liter-nycklar
        for kk in keys:
            if kk.lower().endswith("_l"):
                usage["__LITER_IN_RECIPE__"].append(f"{fp} -> {kk}")

    for k in EXPECTED.keys():
        if usage[k]:
            print(f"✅ {k} används i:")
            for fp in usage[k]:
                print(f"   - {fp}")
        else:
            print(f"⚠️ {k} används inte i någon receptfil (kan vara ok om oljan bara ligger i basrecept).")

    if usage["__LITER_IN_RECIPE__"]:
        print("\n⚠️ Recept innehåller liter-nycklar (bör bytas till kg/gram):")
        for item in usage["__LITER_IN_RECIPE__"]:
            print(f" - {item}")
    else:
        print("\n✅ Inga liter-nycklar hittades i recepten.")

    print("\n=== 4) Snabbkoll i kod: finns hårdkodade oljenycklar med _l? ===")
    code_hits = []
    for fp in glob.glob("*.py"):
        try:
            txt = open(fp, "r", encoding="utf-8").read()
        except Exception:
            continue
        if re.search(r"olivolja.*_l|rapsolja.*_l|_l['\"]", txt):
            code_hits.append(fp)
    if code_hits:
        print("⚠️ Möjliga liter-referenser hittade i:")
        for fp in code_hits:
            print(f" - {fp}")
    else:
        print("✅ Inga uppenbara liter-referenser hittade i .py-filerna.")

    print("\nKLART.")

if __name__ == "__main__":
    main()
