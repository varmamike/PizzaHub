import os
import json
from pathlib import Path

# Justera tolerans här (kr)
TOLERANCE_SEK = 0.10

DATA_DIR = Path("data")
RECEPT_DIR = DATA_DIR / "recept"
PRICES_PATH = DATA_DIR / "prices.csv"

# ---- Hjälpfunktioner ----
def list_recipe_files():
    if not RECEPT_DIR.exists():
        raise FileNotFoundError(f"Hittar inte {RECEPT_DIR}")
    return sorted([p for p in RECEPT_DIR.glob("*.json") if p.is_file()])

def load_json(path: Path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def is_sellable_pizza(recipe: dict) -> bool:
    # Vi räknar bara "pizza" (inte topping/base)
    t = (recipe.get("type") or "").strip().lower()
    c = (recipe.get("category") or "").strip().lower()
    # robust: vissa filer kan sakna category
    return (t == "pizza") or (c == "pizza")

# ---- Importera samma motor som appen använder ----
# Antagande: cost_utils.py har en funktion som kan räkna kostnad per receptnamn/fil.
# Vi försöker hitta en rimlig API-yta utan att du behöver ändra cost_utils.
import cost_utils

def calc_via_cost_utils(recipe_path: Path) -> float:
    """
    Försöker använda cost_utils på ett robust sätt.
    Anpassad för projekt där cost_utils har någon av följande:
      - calculate_recipe_cost(recipe_dict, ...)
      - calculate_cost_for_recipe_file(path, ...)
      - get_recipe_cost(path_or_dict, ...)
    """
    recipe = load_json(recipe_path)

    # Vanliga funktionsnamn (vi testar i ordning)
    if hasattr(cost_utils, "calculate_cost_for_recipe_file"):
        return float(cost_utils.calculate_cost_for_recipe_file(str(recipe_path)))

    if hasattr(cost_utils, "get_recipe_cost"):
        return float(cost_utils.get_recipe_cost(recipe))

    if hasattr(cost_utils, "calculate_recipe_cost"):
        # calculate_recipe_cost(recipe, prices_path=..., recipes_dir=...)
        try:
            return float(cost_utils.calculate_recipe_cost(
                recipe,
                prices_path=str(PRICES_PATH),
                recipes_dir=str(RECEPT_DIR),
            ))
        except TypeError:
            # fallback: enklare signatur
            return float(cost_utils.calculate_recipe_cost(recipe))

    raise RuntimeError(
        "Hittar ingen känd kostnadsfunktion i cost_utils.py. "
        "Jag förväntade mig calculate_cost_for_recipe_file / get_recipe_cost / calculate_recipe_cost."
    )

# ---- Kör test ----
def main():
    if not PRICES_PATH.exists():
        raise FileNotFoundError(f"Hittar inte {PRICES_PATH}")

    recipe_files = list_recipe_files()
    pizzas = []
    for p in recipe_files:
        r = load_json(p)
        if is_sellable_pizza(r):
            pizzas.append((r.get("name", p.stem), p))

    if not pizzas:
        print("❌ Hittade inga pizzarecept att testa (type/category='pizza').")
        return

    print(f"✅ Testar {len(pizzas)} pizzor. Tolerans: ±{TOLERANCE_SEK:.2f} kr\n")

    failures = []
    for name, path in pizzas:
        try:
            cost = calc_via_cost_utils(path)
        except Exception as e:
            failures.append((name, "KUNDE INTE RÄKNA", str(e)))
            continue

        # Bara sanity-check (inte en jämförelse än)
        if cost < 0 or cost > 200:
            failures.append((name, "ORIMLIG KOSTNAD", f"{cost:.2f} kr"))

        print(f"- {name:30s} {cost:8.2f} kr")

    print("\n--- RESULTAT ---")
    if failures:
        print("❌ Problem hittade:")
        for f in failures:
            print(f"  - {f[0]}: {f[1]} ({f[2]})")
        raise SystemExit(1)

    print("✅ OK: Alla pizzor kan räknas och inga orimliga kostnader hittades.")
    print("Tips: Vill du göra en 'diff' mot calculate_pizza_costs.py också, säg till så kopplar vi ihop dem i samma test.")

if __name__ == "__main__":
    main()
