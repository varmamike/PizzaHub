import csv
import glob
import json
import os
from datetime import datetime

# ---- INSTÄLLNINGAR (låsta enligt dina uppmätta data) ----
OLIVOLJA_DENSITY_KG_PER_L = 0.912   # 3 L = 2736 g
RAPSOLJA_DENSITY_KG_PER_L  = 0.9148 # 5 L = 4574 g

PRICES = {
    "olivolja_biodynamisk_demeter_kg": 204.31,  # kr/kg
    "rapsolja_kg": 74.78,                       # kr/kg
    "vatten_kg": 0.0,                           # kr/kg
}

REMOVE_KEYS = {"olivolja_l", "vatten_l"}

# Kolla båda mappstrukturerna – ni har haft båda tidigare
RECIPE_GLOBS = ["data/recept/*.json", "recept/*.json"]

# ---- HJÄLPFUNKTIONER ----
def backup_file(path: str):
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = f"{path}.bak_{ts}"
    with open(path, "rb") as fsrc:
        data = fsrc.read()
    with open(backup, "wb") as fdst:
        fdst.write(data)
    return backup

def read_prices(path="data/prices.csv"):
    if not os.path.exists(path):
        raise FileNotFoundError(f"Hittar inte {path}")
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    # normalisera
    for r in rows:
        r["ingredient"] = (r.get("ingredient") or "").strip()
        r["unit"] = (r.get("unit") or "").strip()
        r["currency"] = (r.get("currency") or "SEK").strip()
        try:
            r["price_per_unit"] = float(r.get("price_per_unit"))
        except Exception:
            r["price_per_unit"] = None
        r["updated_at"] = (r.get("updated_at") or "").strip()
    return rows

def write_prices(rows, path="data/prices.csv"):
    fieldnames = ["ingredient", "unit", "price_per_unit", "currency", "updated_at"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({
                "ingredient": r["ingredient"],
                "unit": r["unit"],
                "price_per_unit": f"{float(r['price_per_unit']):.2f}" if r["price_per_unit"] is not None else "",
                "currency": r.get("currency") or "SEK",
                "updated_at": r.get("updated_at") or "",
            })

def upsert_price(rows, key, unit, price, currency="SEK", updated_at=None):
    updated_at = updated_at or datetime.now().strftime("%Y-%m-%d")
    found = False
    for r in rows:
        if r["ingredient"] == key:
            r["unit"] = unit
            r["price_per_unit"] = float(price)
            r["currency"] = currency
            r["updated_at"] = updated_at
            found = True
            break
    if not found:
        rows.append({
            "ingredient": key,
            "unit": unit,
            "price_per_unit": float(price),
            "currency": currency,
            "updated_at": updated_at
        })
    return rows

def remove_price_keys(rows, keys_to_remove):
    return [r for r in rows if r["ingredient"] not in keys_to_remove]

def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_ing_key(ing: dict):
    # stöd för flera format
    return ing.get("ingredient") or ing.get("key") or ing.get("name")

def set_ing_key(ing: dict, new_key: str):
    # behåll samma fältnamn som fanns
    if "ingredient" in ing:
        ing["ingredient"] = new_key
    elif "key" in ing:
        ing["key"] = new_key
    elif "name" in ing:
        ing["name"] = new_key
    else:
        ing["ingredient"] = new_key

def get_qty_unit(ing: dict):
    # stöd för amount/qty och unit
    qty = None
    if "qty" in ing:
        qty = ing["qty"]
    elif "amount" in ing:
        qty = ing["amount"]
    elif "quantity" in ing:
        qty = ing["quantity"]

    unit = ing.get("unit")
    return qty, unit

def set_qty_unit(ing: dict, qty, unit):
    # skriv tillbaka i samma fält som fanns
    if "qty" in ing:
        ing["qty"] = qty
    elif "amount" in ing:
        ing["amount"] = qty
    elif "quantity" in ing:
        ing["quantity"] = qty
    else:
        ing["qty"] = qty
    ing["unit"] = unit

def convert_l_to_kg(key, liters: float):
    if key == "olivolja_l":
        return liters * OLIVOLJA_DENSITY_KG_PER_L
    if key == "rapsolja_l":
        return liters * RAPSOLJA_DENSITY_KG_PER_L
    if key == "vatten_l":
        return liters * 1.0
    return None

def fix_recipe_file(path: str):
    data = load_json(path)
    if "ingredients" not in data or not isinstance(data["ingredients"], list):
        return 0

    changed = 0
    for ing in data["ingredients"]:
        if not isinstance(ing, dict):
            continue

        k = get_ing_key(ing)
        if not k:
            continue
        k = str(k).strip()

        qty, unit = get_qty_unit(ing)

        # Endast fixa liter-nycklar vi vet om
        if k in ("olivolja_l", "vatten_l"):
            # Försök tolka mängd
            try:
                liters = float(qty) if qty is not None else None
            except Exception:
                liters = None

            # Om unit inte är satt men nyckeln slutar på _l, anta liter
            if liters is None:
                continue  # kan inte konvertera utan siffra

            kg = convert_l_to_kg(k, liters)
            if kg is None:
                continue

            # Byt nyckel + mängd + enhet
            if k == "olivolja_l":
                set_ing_key(ing, "olivolja_biodynamisk_demeter_kg")
            elif k == "vatten_l":
                set_ing_key(ing, "vatten_kg")

            set_qty_unit(ing, round(kg, 6), "kg")
            changed += 1

    if changed:
        backup = backup_file(path)
        save_json(path, data)
        print(f"✅ {os.path.basename(path)} uppdaterad ({changed} ändringar). Backup: {os.path.basename(backup)}")
    return changed

def main():
    print("\n=== STEG 1: prices.csv – backup + korrigering ===")
    prices_path = "data/prices.csv"
    backup = backup_file(prices_path)
    rows = read_prices(prices_path)

    # ta bort liter-rader
    rows = remove_price_keys(rows, REMOVE_KEYS)

    # säkerställ kg-rader med rätt priser
    today = datetime.now().strftime("%Y-%m-%d")
    rows = upsert_price(rows, "olivolja_biodynamisk_demeter_kg", "kg", PRICES["olivolja_biodynamisk_demeter_kg"], "SEK", today)
    rows = upsert_price(rows, "rapsolja_kg", "kg", PRICES["rapsolja_kg"], "SEK", today)
    rows = upsert_price(rows, "vatten_kg", "kg", PRICES["vatten_kg"], "SEK", today)

    # sortera snyggt
    rows = sorted(rows, key=lambda r: r["ingredient"].lower())

    write_prices(rows, prices_path)
    print(f"✅ prices.csv uppdaterad. Backup: {os.path.basename(backup)}")
    print("   - Tog bort: olivolja_l, vatten_l")
    print("   - Säkrade: olivolja_biodynamisk_demeter_kg, rapsolja_kg, vatten_kg")

    print("\n=== STEG 2: Recept – byt bort _l-nycklar ===")
    files = []
    for pat in RECIPE_GLOBS:
        files.extend(glob.glob(pat))
    files = sorted(set(files))

    if not files:
        print("⚠️ Hittade inga receptfiler i data/recept/ eller recept/.")
        return

    total_changes = 0
    for fp in files:
        total_changes += fix_recipe_file(fp)

    print("\n=== KLART ===")
    print(f"Totala recept-ändringar: {total_changes}")
    print("Nästa: kör gärna din validering igen (validate_oils.py) för kvitto.\n")

if __name__ == "__main__":
    main()
