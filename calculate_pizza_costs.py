import json
import glob
import os
from cost_utils import load_prices, compute_raw_cost, load_overhead, overhead_per_pizza

RECIPE_GLOBS = ["data/recept/*.json"]

# --- Rapportfilter (för att undvika basrecept och pizzor vi inte vill räkna än) ---
EXCLUDE_PIZZAS = {
    "Biodynamic Giardiniera",  # vänta tills Mike ger riktiga priser/OK
}
EXCLUDE_NAME_PREFIXES = (
    "Pizzadeg",  # exkluderar Pizzadeg 270g och Pizzadeg Kalljaesning ur pizzalistan
)

def load_recipe(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def calculate_all():
    prices = load_prices()
    overhead = load_overhead()
    oh_per_pizza = overhead_per_pizza(overhead)
    
    files = []
    for pat in RECIPE_GLOBS:
        files.extend(glob.glob(pat))
    files = sorted(set(files))
    
    if not files:
        print("Inga receptfiler hittade.")
        return
    
    print("\n" + "="*70)
    print("PIZZAKOSTNADSBERÄKNING")
    print("="*70)
    print(f"\nOverhead per pizza: {oh_per_pizza:.2f} kr")
    print("-"*70)
    
    total_all = 0.0
    count = 0
    
    for fp in files:
        recipe = load_recipe(fp)
        name = recipe.get("name") or os.path.splitext(os.path.basename(fp))[0]
        ingredients = recipe.get("ingredients", [])
        
        if not ingredients:
            continue
        # Filter: endast type="pizza" (exkluderar basrecept)
        recipe_type = (recipe.get("type") or "").lower()
        if recipe_type != "pizza":
            continue
        # Filter: räkna bara pizzor vi vill rapportera nu
        if name in EXCLUDE_PIZZAS:
            continue
        if name.startswith(EXCLUDE_NAME_PREFIXES):
            continue
        
        raw_cost, missing, breakdown, bases = compute_raw_cost(ingredients, prices)
        total_cost = raw_cost + oh_per_pizza
        
        print(f"\n{name}")
        print("-" * len(name))
        
        for item in breakdown:
            if item.get("cost") is not None:
                print(f"  {item['name']:30s} {item['qty']:>8.2f} {item['unit']:4s} = {item['cost']:>8.2f} kr")
        
        for base in bases:
            print(f"  [BAS] {base['name']:27s} {base['qty']:>8.2f} {base['unit']:4s} = {base['expanded_cost']:>8.2f} kr")
        
        if missing:
            print(f"  ⚠️ Saknade priser: {', '.join(missing)}")
        
        print(f"  {'Råvarukostnad':30s} {'':>8s} {'':4s} = {raw_cost:>8.2f} kr")
        print(f"  {'+ Overhead':30s} {'':>8s} {'':4s} = {oh_per_pizza:>8.2f} kr")
        print(f"  {'TOTALT':30s} {'':>8s} {'':4s} = {total_cost:>8.2f} kr")
        
        total_all += raw_cost
        count += 1
    
    print("\n" + "="*70)
    print(f"Totalt {count} recept analyserade")
    print(f"Genomsnittlig råvarukostnad: {total_all/count:.2f} kr" if count > 0 else "")
    print("="*70 + "\n")

if __name__ == "__main__":
    calculate_all()
