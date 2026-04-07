#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import json
import csv
from typing import Dict, Any, List, Tuple, Set

RECEPT_DIR = "data/recept"
PRICES_CSV = "data/prices.csv"

ALLOWED_UNITS = {"g", "kg"}
ALLOWED_UNITS_BASE = {"g", "kg", "st"}
ZERO_PRICE_ALLOWED = {"vatten_kg"}

EXCLUDE_PIZZAS = {
    "Biodynamic Giardiniera",
}
EXCLUDE_NAME_PREFIXES = (
    "Pizzadeg",
)

def load_prices(path: str) -> Dict[str, float]:
    prices = {}
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            key = (row.get("ingredient") or "").strip()
            p = float((row.get("price_per_unit") or "0").strip())
            if key:
                prices[key] = p
    return prices

def list_recipes(folder: str) -> List[str]:
    return sorted([os.path.join(folder, x) for x in os.listdir(folder) if x.endswith(".json")])

def load_json(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def normalize_ing(ing: Dict[str, Any]) -> Tuple[str, float, str]:
    name = (ing.get("key") or ing.get("name") or "").strip()
    unit = (ing.get("unit") or "").strip().lower()
    qty = ing.get("qty")
    if qty is None:
        qty = ing.get("amount")
    qty = float(qty)
    return name, qty, unit

def build_recipe_index(files: List[str]) -> Dict[str, str]:
    idx = {}
    for fp in files:
        data = load_json(fp)
        nm = (data.get("name") or "").strip()
        base = os.path.splitext(os.path.basename(fp))[0]
        if nm:
            idx[nm] = fp
        idx[base] = fp
    return idx

def qty_to_kg(qty: float, unit: str) -> float:
    if unit == "kg":
        return qty
    if unit == "g":
        return qty / 1000.0
    raise ValueError(f"Otillåten enhet: {unit}")

def calc_cost_for_item(name: str, qty: float, unit: str, prices: Dict[str, float]) -> float:
    if name not in prices:
        raise KeyError(f"Saknar pris för {name}")
    price = prices[name]

    if name.endswith("_g"):
        if unit == "g":
            return qty * price
        if unit == "kg":
            return (qty * 1000.0) * price
        raise ValueError(f"Otillåten enhet: {unit}")

    kg = qty_to_kg(qty, unit)
    return kg * price

def calc_recipe_cost(recipe_name: str,
                     recipe: Dict[str, Any],
                     recipe_index: Dict[str, str],
                     prices: Dict[str, float],
                     stack: List[str]) -> Tuple[float, List[Tuple[str, float, str, float]]]:
    """
    Returnerar:
    - total kostnad
    - lista rader: (ingredient_name, qty, unit, cost)
    Expanderar basrecept rekursivt.
    """
    total = 0.0
    rows: List[Tuple[str, float, str, float]] = []

    ings = recipe.get("ingredients") or []
    for ing in ings:
        nm, qty, unit = normalize_ing(ing)
        
        # Kolla om det är ett basrecept
        is_base = nm in recipe_index
        allowed = ALLOWED_UNITS_BASE if is_base else ALLOWED_UNITS
        if unit not in allowed:
            raise ValueError(f"{recipe_name}: Otillåten enhet {unit} för {nm}")

        # Basrecept?
        if is_base:
            if nm in stack:
                chain = " -> ".join(stack + [nm])
                raise ValueError(f"Rekursions-loop: {chain}")
            child = load_json(recipe_index[nm])
            stack.append(nm)
            child_cost, child_rows = calc_recipe_cost(nm, child, recipe_index, prices, stack)
            stack.pop()
            total += child_cost
            rows.extend(child_rows)
            continue

        # Råvara
        c = calc_cost_for_item(nm, qty, unit, prices)
        total += c
        rows.append((nm, qty, unit, c))

    return total, rows

def main():
    prices = load_prices(PRICES_CSV)
    files = list_recipes(RECEPT_DIR)
    idx = build_recipe_index(files)

    pizzas = []
    for fp in files:
        r = load_json(fp)
        rtype = (r.get("type") or "").strip().lower()
        if rtype != "pizza":
            continue
        name = r.get("name") or os.path.splitext(os.path.basename(fp))[0]
        
        if name in EXCLUDE_PIZZAS:
            continue
        if name.startswith(EXCLUDE_NAME_PREFIXES):
            continue
        
        cost, rows = calc_recipe_cost(name, r, idx, prices, stack=[name])
        pizzas.append((name, fp, cost, rows))

    # Skriv tabell
    print("\n🍕 Varma Pizza Hub – Kostnadsöversikt (råvaror)\n")
    for name, fp, cost, rows in pizzas:
        print(f"== {name} ==")
        print(f"Fil: {fp}")
        # Summera per ingrediensnamn
        from collections import defaultdict
        sum_cost = defaultdict(float)
        for nm, qty, unit, c in rows:
            sum_cost[nm] += c
        for nm in sorted(sum_cost.keys()):
            print(f"  - {nm}: {sum_cost[nm]:.2f} kr")
        print(f"  => Total råvarukostnad: {cost:.2f} kr\n")

    # Sammanställning
    print("📌 Sammanställning")
    for name, _, cost, _ in sorted(pizzas, key=lambda x: x[0].lower()):
        print(f"- {name}: {cost:.2f} kr")

if __name__ == "__main__":
    main()
