import json, os, sys

REC_DIR = "data/recept"
LAGER_FILE = "lager.json"

def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def find_recipe_file(filename):
    p = os.path.join(REC_DIR, filename)
    return p if os.path.exists(p) else None

def get_ingredients(obj):
    # Stöd både key/qty och name/amount
    ings = obj.get("ingredients", [])
    out = []
    for ing in ings:
        key = ing.get("key") or ing.get("name") or ing.get("ingredient")
        qty = ing.get("qty") or ing.get("amount") or ing.get("quantity")
        unit = ing.get("unit")
        out.append((key, qty, unit))
    return out

def main():
    errors = []

    paprika_path = find_recipe_file("paprika_chiliolja.json")
    hotpot_path = None
    # Hot potato kan heta lite olika – hitta första som matchar
    for cand in ["pizza_hot_potato.json", "pizza_hotpotato.json", "pizza_hot_potato_v2.json"]:
        p = find_recipe_file(cand)
        if p:
            hotpot_path = p
            break

    if not paprika_path:
        errors.append("HITTAR INTE: data/recept/paprika_chiliolja.json")
    else:
        paprika = load_json(paprika_path)
        t = paprika.get("type")
        c = paprika.get("category")
        if t == "pizza" or c == "pizza":
            errors.append("FEL: paprika_chiliolja.json är klassad som PIZZA (ska vara topping).")
        if t not in ("topping", "base", "component"):
            errors.append(f"VARNING: type='{t}' (rekommenderat: 'topping').")
        print("✅ Hittade paprika_chiliolja.json")
        print(f"   type={t}, category={c}")

    if not hotpot_path:
        errors.append("HITTAR INTE: pizza_hot_potato.json i data/recept/")
    else:
        hotpot = load_json(hotpot_path)
        ings = get_ingredients(hotpot)
        found = False
        for key, qty, unit in ings:
            if key in ("paprika_chiliolja", "Paprika Chiliolja", "Paprika-Chiliolja"):
                found = True
                print(f"✅ Hot Potato refererar paprika_chiliolja: qty={qty}, unit={unit}")
                # Kontrollera 20g = 0.02 kg eller 20 g
                ok = False
                try:
                    q = float(qty)
                    if unit == "kg" and abs(q - 0.02) < 1e-6:
                        ok = True
                    if unit == "g" and abs(q - 20.0) < 1e-6:
                        ok = True
                except Exception:
                    pass
                if not ok:
                    errors.append("FEL: Hot Potato använder paprika_chiliolja men mängd/enhet är inte 20 g (0.02 kg).")
        if not found:
            errors.append("FEL: Hot Potato saknar paprika_chiliolja (ska vara 20 g).")

    # Kontrollera att den INTE ligger som säljbar i lager.json
    if os.path.exists(LAGER_FILE):
        lager = load_json(LAGER_FILE)
        if isinstance(lager, dict):
            for k in lager.keys():
                if "chiliolja" in k.lower() or "paprika" in k.lower():
                    # Om någon lagt in oljan som produkt i lager
                    if "Pizza" not in k:
                        errors.append(f"FEL: Lager innehåller '{k}' (olja ska inte ligga i lager som produkt).")
        print("✅ lager.json kontrollerad")
    else:
        print("ℹ️ lager.json finns inte (ok om ni inte kör lagerläge just nu).")

    print("\n--- RESULTAT ---")
    if errors:
        print("❌ Problem hittade:")
        for e in errors:
            print(" -", e)
        sys.exit(1)
    else:
        print("✅ Allt korrekt: Oljan är intern topping, Hot Potato använder 20 g, och oljan är inte säljprodukt i lager.")

if __name__ == "__main__":
    main()
