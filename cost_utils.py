import csv
import os
import json
import re
from datetime import datetime

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")

NAME_MAP = {
    "vetemjol": "vetemjol_kg",
    "vetemjöl": "vetemjol_kg",
    "vatten": "vatten_kg",
    "vatten_kg": "vatten_kg",
    "salt": "salt_kg",
    "jast": "jast_kg",
    "jäst": "jast_kg",
    "jast_kg": "jast_kg",
    "olivolja": "olivolja_biodynamisk_demeter_kg",
    "olivolja_biodynamisk_demeter_kg": "olivolja_biodynamisk_demeter_kg",
    "rapsolja": "rapsolja_kg",
    "rapsolja_kg": "rapsolja_kg",
    "tomatkross": "tomatkross_kg",
    "mozzarella": "mozzarella_kg",
    "basilika": "basilika_kg",
    "chili": "chili_farsk_kg",
    "chili_farsk_kg": "chili_farsk_kg",
    "torkad_chili_kg": "torkad_chili_kg",
    "morot": "morot_kg",
    "potatis": "potatis_kg",
    "purjolok": "purjolok_kg",
    "purjolök": "purjolok_kg",
    "rodbeta": "rodbeta_kg",
    "rödbeta": "rodbeta_kg",
    "rodlok": "rodlok_kg",
    "rödlök": "rodlok_kg",
    "gul_lok": "gul_lok_kg",
    "gul lök": "gul_lok_kg",
    "spenatpesto": "spenatpesto_kg",
    "giardiniera": "giardiniera_kg",
    "humlanost": "humlanost_kg",
    "tomatsas": "tomatsas_kg",
    "tomatsås": "tomatsas_kg",
    "rosmarin": "rosmarin_kg",
    "rosmarin_kg": "rosmarin_kg",
    "svartpeppar": "svartpeppar_kg",
    "svartpeppar_kg": "svartpeppar_kg",
    "mejram": "mejram_kg",
    "mejram_kg": "mejram_kg",
    "vitlok": "vitlok_kg",
    "vitlök": "vitlok_kg",
    "vitlok_kg": "vitlok_kg",
    "tomatpure": "tomatpure_kg",
    "tomatpuré": "tomatpure_kg",
    "tomatpure_kg": "tomatpure_kg",
    "pizzadeg 270g": "__BASE__pizzadeg_270g.json",
    "pizzadeg_270g": "__BASE__pizzadeg_270g.json",
    "tomatsas bas": "__BASE__tomatsas_bas.json",
    "tomatsås bas": "__BASE__tomatsas_bas.json",
    "tomatsas_bas": "__BASE__tomatsas_bas.json",
    "oregano_kg": "oregano_kg",
    "pizzasas_kg": "pizzasas_kg",
    "pizzasås": "pizzasas_kg",
    "topping_carrot_onion": "__BASE__topping_carrot_onion.json",
    "topping_hot_potato": "__BASE__topping_hot_potato.json",
    "topping_beetroot_leek": "__BASE__topping_beetroot_leek.json",
    "paprika_chiliolja": "__BASE__paprika_chiliolja.json",
    "spenatpesto_kg": "spenatpesto_kg",
    "getost_kg": "getost_kg",
    "gronkal_kg": "gronkal_kg",
    "timjan_kg": "timjan_kg",
    "paprika_farsk_kg": "paprika_farsk_kg",
    "rod_paprika_kg": "rod_paprika_kg",
}

def _norm(s: str) -> str:
    s = (s or "").strip().lower()
    s = s.replace("å", "a").replace("ä", "a").replace("ö", "o")
    s = re.sub(r"\s+", " ", s)
    return s

def map_ingredient_name(human_name: str):
    key = NAME_MAP.get(_norm(human_name))
    if key is not None:
        return key
    n = _norm(human_name)
    for k, v in NAME_MAP.items():
        if k and k in n:
            return v
    return None

RECEPT_DIR = os.path.join(DATA_DIR, "recept")
PRICES_PATH = os.path.join(DATA_DIR, "prices.csv")

PACKREGLER = {
    "Pizza Margarita": 28,
    "Pizza Bottnar med Tomatsås": 28,
}

def emballagekostnad_per_pizza(pizzanamn):
    innerpase = 1.03
    kuvert = 3.82
    pizzaetikett = 1.39
    kartong = 24.80
    kartongetikett = 1.39
    
    per_lada = PACKREGLER.get(pizzanamn, 20)
    
    return (
        innerpase +
        kuvert +
        pizzaetikett +
        (kartong / per_lada) +
        (kartongetikett / per_lada)
    )

def get_prices_path(profile=None):
    if profile and profile != "standard":
        profile_path = os.path.join(DATA_DIR, f"prices_{profile}.csv")
        if os.path.exists(profile_path):
            return profile_path
    return PRICES_PATH

def load_base_recipe(filename):
    path = os.path.join(RECEPT_DIR, filename)
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def expand_base(base_filename, qty, unit, prices, depth=0):
    if depth > 5:
        return 0.0, [], []
    
    base = load_base_recipe(base_filename)
    if not base:
        return 0.0, [base_filename], []
    
    if "yield_kg" in base:
        yield_amount = float(base["yield_kg"])
        yield_unit = "kg"
    else:
        yield_amount = base.get("yields") or base.get("yield_amount", 1)
        try:
            yield_amount = float(yield_amount)
        except:
            yield_amount = 1.0
        if yield_amount <= 0:
            yield_amount = 1.0
        yield_unit = (base.get("unit") or base.get("yield_unit") or "").lower().strip()
    
    qty_normalized = float(qty)
    if unit == "st":
        scale = qty_normalized / yield_amount
    else:
        if unit == "g" and yield_unit == "kg":
            qty_normalized = qty_normalized / 1000.0
        elif unit == "kg" and yield_unit == "g":
            qty_normalized = qty_normalized * 1000.0
        scale = qty_normalized / yield_amount
    
    base_ingredients = base.get("ingredients", [])
    total = 0.0
    missing = []
    breakdown = []
    
    for ing in base_ingredients:
        ing_name = (ing.get("name") or ing.get("key") or "").strip()
        try:
            ing_amt = float(ing.get("amount") or ing.get("qty") or 0) * scale
        except:
            ing_amt = 0.0
        ing_unit = (ing.get("unit") or "").strip()
        
        price_key = map_ingredient_name(ing_name)
        
        if price_key and price_key.startswith("__BASE__"):
            sub_file = price_key[8:]
            sub_cost, sub_missing, sub_breakdown = expand_base(sub_file, ing_amt, ing_unit, prices, depth+1)
            total += sub_cost
            missing.extend(sub_missing)
            breakdown.extend(sub_breakdown)
            continue
        
        if not price_key:
            missing.append(ing_name)
            continue
        
        price_row = prices.get(price_key)
        if not price_row:
            missing.append(ing_name)
            continue
        
        price_unit = price_row.get("unit", "")
        qty_norm = normalize_qty_to_price_unit(ing_amt, ing_unit, price_unit)
        cost = qty_norm * float(price_row.get("price_per_unit", 0))
        total += cost
        
        breakdown.append({
            "key": price_key, "name": ing_name, "qty": ing_amt, "unit": ing_unit,
            "price_unit": price_unit, "price_per_unit": price_row.get("price_per_unit"),
            "cost": cost, "from_base": base_filename
        })
    
    return total, missing, breakdown
OVERHEAD_PATH = os.path.join(DATA_DIR, "overhead.json")


def load_prices(profile=None):
    """
    Returns dict:
      { ingredient_key: {unit: str, price_per_unit: float, currency: str, updated_at: str} }
    """
    prices = {}
    path = get_prices_path(profile)
    if not os.path.exists(path):
        return prices

    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            key = (row.get("ingredient") or "").strip()
            if not key:
                continue
            try:
                ppu = float(row.get("price_per_unit", "0").replace(",", "."))
            except Exception:
                ppu = 0.0
            prices[key] = {
                "unit": (row.get("unit") or "").strip(),
                "price_per_unit": ppu,
                "currency": (row.get("currency") or "").strip() or "SEK",
                "updated_at": (row.get("updated_at") or "").strip()
            }
    return prices


def load_overhead():
    if not os.path.exists(OVERHEAD_PATH):
        return {
            "enabled": False,
            "pizzas_per_month": 1,
            "items": [],
            "notes": ""
        }
    with open(OVERHEAD_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def sum_overhead(overhead_obj):
    if not overhead_obj.get("enabled", False):
        return 0.0
    
    total = 0.0
    items = overhead_obj.get("items", [])
    if isinstance(items, list):
        for item in items:
            try:
                total += float(item.get("monthly_sek", 0))
            except Exception:
                pass
    else:
        costs = overhead_obj.get("costs", {}) or {}
        for _, v in costs.items():
            try:
                total += float(v)
            except Exception:
                pass
    return total


def overhead_per_pizza(overhead_obj):
    if not overhead_obj.get("enabled", False):
        return 0.0
    
    ppm = overhead_obj.get("pizzas_per_month", 1)
    if ppm is None:
        alloc = overhead_obj.get("allocation", {}) or {}
        ppm = alloc.get("pizzas_per_month", 1)
    
    try:
        ppm = float(ppm)
    except Exception:
        ppm = 1.0
    if ppm <= 0:
        ppm = 1.0
    return sum_overhead(overhead_obj) / ppm


def normalize_qty_to_price_unit(qty, qty_unit, price_unit):
    """
    Converts qty to same unit as price_unit when possible.
    Supports:
      g <-> kg
      ml <-> l
      st -> st (no conversion)
    """
    if not qty_unit or not price_unit or qty_unit == price_unit:
        return qty

    if qty_unit == "g" and price_unit == "kg":
        return qty / 1000.0
    if qty_unit == "kg" and price_unit == "g":
        return qty * 1000.0

    if qty_unit == "ml" and price_unit == "l":
        return qty / 1000.0
    if qty_unit == "l" and price_unit == "ml":
        return qty * 1000.0

    return qty


def normalize_ingredient(item):
    """
    Normalizes ingredient dict to canonical format.
    Supports both formats:
      - {"key": "...", "qty": 123, "unit": "g"}
      - {"name": "...", "amount": 123, "unit": "g"}
    Returns: {"key": str, "qty": float, "unit": str, "original_name": str}
    """
    original_name = (item.get("key") or item.get("ingredient") or item.get("name") or "").strip()
    
    mapped_key = map_ingredient_name(original_name)
    if mapped_key:
        key = mapped_key
    else:
        key = original_name.lower().replace(" ", "_").replace("(", "").replace(")", "")
    
    try:
        qty = float(item.get("qty") or item.get("amount") or 0)
    except Exception:
        qty = 0.0
    
    unit = (item.get("unit") or "").strip()
    
    return {"key": key, "qty": qty, "unit": unit, "original_name": original_name}


def compute_raw_cost(ingredients_list, prices):
    """
    ingredients_list expected items (supports both formats):
      {"key": "...", "qty": 123, "unit": "g"}
      {"name": "...", "amount": 123, "unit": "g"}
    Returns:
      total_raw_cost, missing_prices(list), breakdown(list), bases(list)
    """
    total = 0.0
    missing = []
    breakdown = []
    bases = []

    for item in ingredients_list:
        original_name = (item.get("key") or item.get("ingredient") or item.get("name") or "").strip()
        
        try:
            qty = float(item.get("qty") or item.get("amount") or 0)
        except Exception:
            qty = 0.0
        qty_unit = (item.get("unit") or "").strip()

        price_key = map_ingredient_name(original_name)
        
        if price_key is None:
            missing.append(original_name)
            continue
        
        if price_key.startswith("__BASE__"):
            base_file = price_key[8:]
            base_cost, base_missing, base_breakdown = expand_base(base_file, qty, qty_unit, prices)
            total += base_cost
            missing.extend(base_missing)
            breakdown.extend(base_breakdown)
            bases.append({
                "name": original_name, "qty": qty, "unit": qty_unit,
                "base_file": base_file, "expanded_cost": base_cost
            })
            continue

        price_row = prices.get(price_key)
        if not price_row:
            missing.append(original_name)
            breakdown.append({
                "key": price_key, "name": original_name, "qty": qty, "unit": qty_unit,
                "price_unit": None, "price_per_unit": None,
                "cost": None
            })
            continue

        price_unit = price_row.get("unit") or ""
        qty_norm = normalize_qty_to_price_unit(qty, qty_unit, price_unit)
        cost = qty_norm * float(price_row["price_per_unit"])
        total += cost

        breakdown.append({
            "key": price_key, "name": original_name, "qty": qty, "unit": qty_unit,
            "price_unit": price_unit,
            "price_per_unit": price_row["price_per_unit"],
            "cost": cost
        })

    return total, sorted(list(set(missing))), breakdown, bases


def _to_float(x, default=0.0):
    try:
        return float(str(x).replace(",", "."))
    except:
        return default


def _price_per_kg(ingredient_key: str) -> float:
    prices = load_prices()
    if ingredient_key not in prices:
        return 0.0
    unit = prices[ingredient_key]["unit"]
    price = prices[ingredient_key]["price_per_unit"]

    if unit == "kg":
        return price
    if unit == "g":
        return price * 1000.0
    return 0.0


def _recipe_total_weight_g(recipe: dict) -> float:
    total = 0.0
    for ing in recipe.get("ingredients", []):
        if "amount_g" in ing:
            total += _to_float(ing["amount_g"])
        elif "qty" in ing and ing.get("unit","").lower() in ("g","gram"):
            total += _to_float(ing["qty"])
        elif "qty" in ing and ing.get("unit","").lower() in ("kg","kilo"):
            total += _to_float(ing["qty"]) * 1000.0
        elif "amount" in ing and ing.get("unit","").lower() in ("g","gram"):
            total += _to_float(ing["amount"])
        elif "amount" in ing and ing.get("unit","").lower() in ("kg","kilo"):
            total += _to_float(ing["amount"]) * 1000.0
    return total


def _cost_from_ingredients(recipe: dict) -> float:
    cost = 0.0
    prices = load_prices()
    for ing in recipe.get("ingredients", []):
        key = ing.get("ingredient") or ing.get("key") or ing.get("name")
        if not key:
            continue

        grams = None
        if "amount_g" in ing:
            grams = _to_float(ing["amount_g"])
        elif "qty" in ing:
            u = ing.get("unit","").lower()
            q = _to_float(ing["qty"])
            if u in ("g","gram"):
                grams = q
            elif u in ("kg","kilo"):
                grams = q * 1000.0
        elif "amount" in ing:
            u = ing.get("unit","").lower()
            q = _to_float(ing["amount"])
            if u in ("g","gram"):
                grams = q
            elif u in ("kg","kilo"):
                grams = q * 1000.0

        if grams is None:
            continue

        p_kg = _price_per_kg(str(key))
        cost += (grams/1000.0) * p_kg
    return cost


def cost_per_pizza_sek(pizza_name: str) -> float:
    if not os.path.isdir(RECEPT_DIR):
        return 0.0

    for fn in os.listdir(RECEPT_DIR):
        if not fn.endswith(".json"):
            continue
        r = load_base_recipe(fn)
        if not r:
            continue

        if r.get("name") == pizza_name or fn.replace(".json","") == pizza_name:
            return _cost_from_ingredients(r)

    return 0.0


def cost_per_gram_component_sek(component_name: str) -> float:
    if not os.path.isdir(RECEPT_DIR):
        return 0.0

    for fn in os.listdir(RECEPT_DIR):
        if not fn.endswith(".json"):
            continue
        r = load_base_recipe(fn)
        if not r:
            continue
        if r.get("name") == component_name or fn.replace(".json","") == component_name:
            total_g = r.get("yield_g")
            if total_g is None:
                total_g = _recipe_total_weight_g(r)

            total_g = _to_float(total_g)
            if total_g <= 0:
                return 0.0

            total_cost = _cost_from_ingredients(r)
            return total_cost / total_g

    return 0.0


def calculate_cost_for_recipe_file(recipe_path: str, profile=None) -> float:
    """Calculate total raw cost for a recipe file."""
    with open(recipe_path, "r", encoding="utf-8") as f:
        recipe = json.load(f)
    
    ingredients = recipe.get("ingredients", [])
    if not ingredients:
        return 0.0
    
    prices = load_prices(profile)
    total_cost, missing, breakdown, bases = compute_raw_cost(ingredients, prices)
    return total_cost
