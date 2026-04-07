import os
import csv
import json
import shutil
from difflib import get_close_matches

PRICES_CSV = "data/prices.csv"
RECIPES_DIR = "data/recept"

NAME_TO_KEY = {
    "Vetemjöl": "vetemjol_kg",
    "VeteMjöl": "vetemjol_kg",
    "Mjöl": "vetemjol_kg",
    "Vatten": "vatten_l",
    "Salt": "salt_kg",
    "Jäst": "jast_g",
    "Olivolja": "olivolja_l",
    "Rapsolja": "rapsolja_l",
    "Humlanost": "humlanost_kg",
    "Getost": "getost_kg",
    "Tomatkross": "tomatkross_kg",
    "Tomatpuré": "tomatpure_kg",
    "Tomatpure": "tomatpure_kg",
    "Tomatsås": "tomatsas_kg",
    "Tomatsås bas": "tomatsas_kg",
    "Oregano": "oregano_kg",
    "Basilika": "basilika_kg",
    "Mejram": "mejram_kg",
    "Svartpeppar": "svartpeppar_kg",
    "Timjan": "timjan_kg",
    "Rosmarin": "rosmarin_kg",
    "Morot": "morot_kg",
    "Morot (strimlad)": "morot_kg",
    "Potatis": "potatis_kg",
    "Potatis (skivad)": "potatis_kg",
    "Rödbeta": "rodbeta_kg",
    "Rödbeta (tärnad/rostad)": "rodbeta_kg",
    "Purjolök": "purjolok_kg",
    "Purjolök (skivad)": "purjolok_kg",
    "Gul lök": "gul_lok_kg",
    "Gullök": "gul_lok_kg",
    "Gullök (skivad)": "gul_lok_kg",
    "Rödlök": "rodlok_kg",
    "Rödlök (skivad)": "rodlok_kg",
    "Chili": "chili_kg",
    "Grönkål": "gronkal_kg",
    "Gronkal": "gronkal_kg",
    "Spenatpesto": "spenatpesto_kg",
    "Paprika & chili-olja": "paprika_chiliolja_kg",
    "Mozzarella": "mozzarella_kg",
    "Giardiniera (biodynamisk)": "giardiniera_kg",
}

def load_price_keys():
    if not os.path.exists(PRICES_CSV):
        raise FileNotFoundError(f"Hittar inte {PRICES_CSV}")
    keys = set()
    with open(PRICES_CSV, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        if "ingredient" not in r.fieldnames:
            raise ValueError("prices.csv måste ha kolumnen 'ingredient'")
        for row in r:
            k = (row.get("ingredient") or "").strip()
            if k:
                keys.add(k)
    return keys

def normalize(s: str) -> str:
    return str(s).strip()

def map_key(original: str, price_keys: set):
    o = normalize(original)

    if o in price_keys:
        return o, "direct"

    if o in NAME_TO_KEY and NAME_TO_KEY[o] in price_keys:
        return NAME_TO_KEY[o], "direct"

    lo = o.lower()
    if lo in price_keys:
        return lo, "direct"

    matches = get_close_matches(o, list(price_keys), n=1, cutoff=0.86)
    if matches:
        return matches[0], "fuzzy"

    return o, "none"

def fix_recipe_file(path: str, price_keys: set):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    changed = []
    unresolved = []

    for ing in data.get("ingredients", []):
        key_field = None
        for candidate in ("ingredient", "key", "name"):
            if candidate in ing:
                key_field = candidate
                break
        if not key_field:
            continue

        old = ing[key_field]
        new, method = map_key(old, price_keys)

        if method == "none":
            unresolved.append(old)
            continue

        if new != old:
            ing[key_field] = new
            changed.append((old, new, method))

    return data, changed, unresolved

def main():
    price_keys = load_price_keys()

    if not os.path.isdir(RECIPES_DIR):
        raise FileNotFoundError(f"Hittar inte receptmappen {RECIPES_DIR}")

    files = sorted([f for f in os.listdir(RECIPES_DIR) if f.endswith(".json")])
    if not files:
        print("Inga receptfiler hittades i data/recept/")
        return

    total_changed = 0
    total_files_changed = 0
    all_unresolved = {}

    print("\n=== FIX: Mappa ingrediensnamn -> prices.csv-nycklar ===\n")

    for fn in files:
        path = os.path.join(RECIPES_DIR, fn)
        fixed, changed, unresolved = fix_recipe_file(path, price_keys)

        if changed:
            bak = path + ".bak"
            if not os.path.exists(bak):
                shutil.copy2(path, bak)

            with open(path, "w", encoding="utf-8") as f:
                json.dump(fixed, f, ensure_ascii=False, indent=2)

            total_files_changed += 1
            total_changed += len(changed)
            print(f"[OK] {fn}: {len(changed)} ändringar")
            for old, new, method in changed:
                print(f"   - {old}  ->  {new} ({method})")

        if unresolved:
            u = sorted(set(map(str, unresolved)))
            if u:
                all_unresolved[fn] = u

    print("\n=== SUMMERING ===")
    print(f"Filer uppdaterade: {total_files_changed}/{len(files)}")
    print(f"Totalt antal nycklar ändrade: {total_changed}")

    if all_unresolved:
        print("\n⚠️ Kunde inte mappa följande (behöver manuell mapping eller prisrad):")
        for fn, u in all_unresolved.items():
            print(f"- {fn}:")
            for x in u:
                print(f"   • {x}")
        print("\nÅtgärd: Lägg till i NAME_TO_KEY i scriptet eller lägg till nyckeln i prices.csv.\n")
    else:
        print("\n✅ Alla ingrediensnycklar mappades till keys i prices.csv.\n")

if __name__ == "__main__":
    main()
