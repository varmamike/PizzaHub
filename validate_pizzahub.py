#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
PizzaHub – hårdvalidering (fail-fast)
Kör: python validate_pizzahub.py

Validerar:
- Recept i data/recept/*.json
- Nycklar måste finnas i prices.csv ELLER vara basrecept (json i data/recept)
- Tillåtna enheter: g, kg
- Rimlighetscheck: mängder som ser helt orimliga ut flaggas
- Skyddar mot självreferens/rekursions-loop i basrecept
- Vatten får ha pris 0 utan att räknas som "saknas"
"""

import csv
import json
import os
import sys
from typing import Dict, Any, List, Tuple, Set

RECEPT_DIR = "data/recept"
PRICES_CSV = "data/prices.csv"

ALLOWED_UNITS = {"g", "kg"}
ALLOWED_UNITS_BASE = {"g", "kg", "st"}  # "st" tillåtet för basrecept-referenser
# En enkel rimlighetskontroll (kan justeras senare)
MAX_KG_PER_PIZZA_INGREDIENT = 2.0      # ingen ingrediens ska vara flera kg per pizza
MAX_G_PER_PIZZA_INGREDIENT  = 2000.0   # 2000 g = 2 kg

# Ingredienser som får vara 0 kr utan varning (t.ex. vatten)
ZERO_PRICE_ALLOWED = {"vatten_kg"}

# Basrecept = en json-fil i samma receptmapp som refereras av andra
# Exempel: "Pizzadeg 270g" eller "tomatsas_bas" (om ni använder det som komponent)
# Vi avgör basrecept genom att "name"/"key" matchar en fil med samma "name" i JSON
# men vi tillåter också att basrecept refereras som en "name" som motsvarar en json-fil med samma filename utan .json.
def load_prices(path: str) -> Dict[str, float]:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Hittar inte {path}")
    prices = {}
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            key = (row.get("ingredient") or "").strip()
            p = (row.get("price_per_unit") or "").strip()
            if not key:
                continue
            try:
                prices[key] = float(p)
            except Exception:
                raise ValueError(f"Ogiltigt pris i prices.csv för '{key}': '{p}'")
    return prices

def list_json_files(folder: str) -> List[str]:
    if not os.path.isdir(folder):
        raise FileNotFoundError(f"Hittar inte mappen {folder}")
    return sorted([os.path.join(folder, x) for x in os.listdir(folder) if x.lower().endswith(".json")])

def load_json(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def normalize_ing(ing: Dict[str, Any]) -> Tuple[str, float, str]:
    # Stöd både {key, qty, unit} och {name, amount, unit}
    name = (ing.get("key") or ing.get("name") or "").strip()
    unit = (ing.get("unit") or "").strip()
    qty  = ing.get("qty")
    if qty is None:
        qty = ing.get("amount")
    try:
        qty = float(qty)
    except Exception:
        raise ValueError(f"Ogiltig mängd: {qty}")
    return name, qty, unit

def collect_recipe_index(recipe_files: List[str]) -> Dict[str, str]:
    """
    Indexerar receptnamn -> filväg.
    Ett receptnamn kan vara:
    - JSON: { "name": "Pizza Margarita", ... }
    Vi mappar även filename utan .json.
    """
    idx = {}
    for fp in recipe_files:
        data = load_json(fp)
        nm = (data.get("name") or "").strip()
        base = os.path.splitext(os.path.basename(fp))[0]
        if nm:
            idx[nm] = fp
        idx[base] = fp
    return idx

def fail(msg: str):
    print(f"❌ {msg}")
    sys.exit(1)

def warn(msg: str):
    print(f"⚠️  {msg}")

def ok(msg: str):
    print(f"✅ {msg}")

def validate_units(name: str, qty: float, unit: str, file: str, is_base_recipe: bool = False):
    allowed = ALLOWED_UNITS_BASE if is_base_recipe else ALLOWED_UNITS
    if unit not in allowed:
        fail(f"{file}: Ingrediens '{name}' har otillåten enhet '{unit}'. Tillåtna: {sorted(allowed)}")

    # Rimlighet
    if unit == "kg" and qty > MAX_KG_PER_PIZZA_INGREDIENT:
        warn(f"{file}: '{name}' = {qty} kg ser orimligt stort ut per pizza.")
    if unit == "g" and qty > MAX_G_PER_PIZZA_INGREDIENT:
        warn(f"{file}: '{name}' = {qty} g ser orimligt stort ut per pizza.")

def validate_no_self_reference(recipe_name: str, ingredients: List[Dict[str, Any]], file: str):
    for ing in ingredients:
        nm, _, _ = normalize_ing(ing)
        if nm == recipe_name:
            fail(f"{file}: Recept '{recipe_name}' refererar till sig själv som ingrediens ('{nm}').")

def resolve_and_check(recipe_name: str,
                      recipe: Dict[str, Any],
                      recipe_index: Dict[str, str],
                      prices: Dict[str, float],
                      stack: List[str],
                      missing: Set[str],
                      used: Set[str]):
    """
    Går igenom ingredienser. Om ingrediensen är ett basrecept, traversera rekursivt.
    Annars krävs pris i prices.csv.
    """
    file = recipe.get("_file", "okänd fil")
    ingredients = recipe.get("ingredients") or []
    if not isinstance(ingredients, list):
        fail(f"{file}: 'ingredients' måste vara en lista")

    validate_no_self_reference(recipe_name, ingredients, file)

    for ing in ingredients:
        nm, qty, unit = normalize_ing(ing)
        if not nm:
            fail(f"{file}: Hittade ingrediens utan namn/key")
        
        # Kolla om det är ett basrecept först
        is_base = nm in recipe_index
        validate_units(nm, qty, unit, file, is_base_recipe=is_base)

        # Basrecept?
        if is_base:
            if nm in stack:
                chain = " -> ".join(stack + [nm])
                fail(f"Rekursions-loop i basrecept: {chain}")
            # traversera
            child_fp = recipe_index[nm]
            child = load_json(child_fp)
            child["_file"] = child_fp
            stack.append(nm)
            resolve_and_check(nm, child, recipe_index, prices, stack, missing, used)
            stack.pop()
            continue

        # Vanlig råvara: måste ha pris
        used.add(nm)
        if nm not in prices:
            missing.add(nm)
        else:
            # 0-pris är okej om det är tillåtet
            if prices[nm] == 0.0 and nm not in ZERO_PRICE_ALLOWED:
                warn(f"{file}: '{nm}' har pris 0 i prices.csv. Är det meningen?")

def main():
    recipe_files = list_json_files(RECEPT_DIR)
    if not recipe_files:
        fail(f"Inga recept hittades i {RECEPT_DIR}")

    prices = load_prices(PRICES_CSV)
    recipe_index = collect_recipe_index(recipe_files)

    missing_all: Set[str] = set()
    used_all: Set[str] = set()

    # Validera varje pizzarecept (type=pizza om ni använder det fältet)
    for fp in recipe_files:
        r = load_json(fp)
        r["_file"] = fp
        name = (r.get("name") or os.path.splitext(os.path.basename(fp))[0]).strip()

        # Om type finns och inte är pizza, hoppa (t.ex. basrecept)
        rtype = (r.get("type") or "").strip().lower()
        if rtype and rtype != "pizza":
            continue

        resolve_and_check(name, r, recipe_index, prices, stack=[name], missing=missing_all, used=used_all)

    # Rapport
    print("\n--- RAPPORT ---")
    ok(f"Priser i prices.csv: {len(prices)} st")
    ok(f"Receptfiler i {RECEPT_DIR}: {len(recipe_files)} st")
    ok(f"Använda ingrediensnycklar (råvaror): {len(used_all)} st")

    if missing_all:
        print("\n❌ Saknas i prices.csv (stoppar kalkyl tills fix):")
        for m in sorted(missing_all):
            print(f" - {m}")
        sys.exit(2)

    ok("Alla ingredienser har priser (eller är basrecept). Allt OK.")

if __name__ == "__main__":
    main()
