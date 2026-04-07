import os
import csv
import json
from collections import defaultdict

PRICES_CSV = "data/prices.csv"
RECIPES_DIR = "data/recept"

def load_prices():
    if not os.path.exists(PRICES_CSV):
        raise FileNotFoundError(f"Hittar inte {PRICES_CSV}")
    prices = set()
    with open(PRICES_CSV, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        if "ingredient" not in r.fieldnames:
            raise ValueError("prices.csv måste ha kolumnen 'ingredient'")
        for row in r:
            key = (row.get("ingredient") or "").strip()
            if key:
                prices.add(key)
    return prices

def extract_keys_from_recipe(recipe: dict):
    keys = []
    for ing in recipe.get("ingredients", []):
        key = ing.get("ingredient") or ing.get("key") or ing.get("name")
        if key:
            keys.append(str(key).strip())
    return keys

def main():
    prices = load_prices()

    if not os.path.isdir(RECIPES_DIR):
        raise FileNotFoundError(f"Hittar inte receptmappen {RECIPES_DIR}")

    missing_by_recipe = {}
    used_keys = set()

    recipe_files = sorted([f for f in os.listdir(RECIPES_DIR) if f.endswith(".json")])

    for fn in recipe_files:
        path = os.path.join(RECIPES_DIR, fn)
        try:
            with open(path, "r", encoding="utf-8") as f:
                recipe = json.load(f)
        except Exception as e:
            print(f"[FEL] Kan inte läsa {fn}: {e}")
            continue

        keys = extract_keys_from_recipe(recipe)
        for k in keys:
            used_keys.add(k)

        missing = sorted([k for k in keys if k not in prices])
        if missing:
            missing_by_recipe[fn] = missing

    print("\n=== VALIDERING: RECEPT vs PRISLISTA ===")
    print(f"Antal priser i prices.csv: {len(prices)}")
    print(f"Antal unika ingrediensnycklar använda i recept: {len(used_keys)}")
    print(f"Antal receptfiler: {len(recipe_files)}\n")

    if not missing_by_recipe:
        print("✅ Allt ser bra ut: alla ingrediensnycklar i recepten finns i prices.csv\n")
    else:
        print("❌ Saknade priser hittades!\n")
        for fn, miss in missing_by_recipe.items():
            print(f"- {fn}:")
            for k in miss:
                print(f"    • {k}")
        print("\nÅTGÄRD: Lägg till saknade nycklar i data/prices.csv (kolumnen 'ingredient')\n")

    unused_prices = sorted([k for k in prices if k not in used_keys])
    if unused_prices:
        print("ℹ️ Priser som finns i prices.csv men inte används i något recept (kan vara ok):")
        for k in unused_prices:
            print(f"    • {k}")
        print("")
    else:
        print("✅ Inga 'oanvända' priser – allt i prices.csv används i minst ett recept.\n")

if __name__ == "__main__":
    main()
