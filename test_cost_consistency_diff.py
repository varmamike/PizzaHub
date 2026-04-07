import json
import os
from pathlib import Path

TOLERANCE_SEK = 0.10
RECEPT_DIR = Path("data/recept")

def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def is_pizza(recipe):
    t = (recipe.get("type") or "").strip().lower()
    return t == "pizza"

def get_cost_from_calculate_pizza_costs():
    from cost_utils import load_prices, compute_raw_cost
    
    prices = load_prices()
    results = {}
    
    for fp in sorted(RECEPT_DIR.glob("*.json")):
        recipe = load_json(fp)
        if not is_pizza(recipe):
            continue
        
        name = recipe.get("name") or fp.stem
        ingredients = recipe.get("ingredients", [])
        if not ingredients:
            continue
        
        raw_cost, missing, breakdown, bases = compute_raw_cost(ingredients, prices)
        results[name] = raw_cost
    
    return results

def get_cost_from_cost_utils():
    from cost_utils import calculate_cost_for_recipe_file
    
    results = {}
    
    for fp in sorted(RECEPT_DIR.glob("*.json")):
        recipe = load_json(fp)
        if not is_pizza(recipe):
            continue
        
        name = recipe.get("name") or fp.stem
        cost = calculate_cost_for_recipe_file(str(fp))
        results[name] = cost
    
    return results

def main():
    print("=" * 70)
    print("KOSTNADSKONSEKVENSTEST")
    print("Jämför: calculate_pizza_costs.py vs cost_utils.py")
    print(f"Tolerans: ±{TOLERANCE_SEK:.2f} kr")
    print("=" * 70)
    print()
    
    costs_calc = get_cost_from_calculate_pizza_costs()
    costs_utils = get_cost_from_cost_utils()
    
    all_pizzas = sorted(set(costs_calc.keys()) | set(costs_utils.keys()))
    
    if not all_pizzas:
        print("❌ Inga pizzor hittade (type='pizza')")
        return
    
    print(f"{'Pizza':<35} {'calc_costs':>12} {'cost_utils':>12} {'Diff':>10}")
    print("-" * 70)
    
    failures = []
    
    for name in all_pizzas:
        c1 = costs_calc.get(name)
        c2 = costs_utils.get(name)
        
        if c1 is None:
            print(f"{name:<35} {'SAKNAS':>12} {c2:>12.2f} kr {'---':>10}")
            failures.append((name, "Saknas i calculate_pizza_costs"))
            continue
        
        if c2 is None:
            print(f"{name:<35} {c1:>12.2f} kr {'SAKNAS':>12} {'---':>10}")
            failures.append((name, "Saknas i cost_utils"))
            continue
        
        diff = abs(c1 - c2)
        diff_str = f"{diff:+.2f} kr" if diff > 0.001 else "0.00 kr"
        
        status = "✅" if diff <= TOLERANCE_SEK else "❌"
        print(f"{name:<35} {c1:>12.2f} kr {c2:>12.2f} kr {diff_str:>10} {status}")
        
        if diff > TOLERANCE_SEK:
            failures.append((name, f"Differens {diff:.2f} kr > {TOLERANCE_SEK:.2f} kr"))
    
    print()
    print("=" * 70)
    print("RESULTAT")
    print("=" * 70)
    
    if failures:
        print(f"❌ {len(failures)} problem hittade:")
        for name, reason in failures:
            print(f"   - {name}: {reason}")
        raise SystemExit(1)
    else:
        print(f"✅ Alla {len(all_pizzas)} pizzor har konsekvent kostnad (diff ≤ {TOLERANCE_SEK:.2f} kr)")

if __name__ == "__main__":
    main()
