import json, os
from datetime import datetime

INVENTORY_JSON = "inventory.json"
INVENTORY_LOG = "data/inventory_logg.csv"

def _load_inventory():
    if not os.path.exists(INVENTORY_JSON):
        return {}
    with open(INVENTORY_JSON, "r", encoding="utf-8") as f:
        return json.load(f)

def _save_inventory(inv: dict):
    with open(INVENTORY_JSON, "w", encoding="utf-8") as f:
        json.dump(inv, f, ensure_ascii=False, indent=2)

def adjust_inventory(item: str, qty: float, unit: str):
    """
    Drar av från inventarie.
    - pcs: minskar inv["pizzas"][item]
    - g/kg: minskar inv["components"][item]["qty_g"]
    Fungerar även om strukturen inte finns ännu (skapar den).
    """
    inv = _load_inventory()
    unit = unit.lower()

    if unit == "pcs":
        inv.setdefault("pizzas", {})
        inv["pizzas"].setdefault(item, 0.0)
        inv["pizzas"][item] = float(inv["pizzas"][item]) - float(qty)

    elif unit in ("g", "kg"):
        grams = float(qty) * (1000.0 if unit == "kg" else 1.0)
        inv.setdefault("components", {})
        inv["components"].setdefault(item, {"qty_g": 0.0})
        inv["components"][item]["qty_g"] = float(inv["components"][item].get("qty_g", 0.0)) - grams

    _save_inventory(inv)

    os.makedirs("data", exist_ok=True)
    header_needed = not os.path.exists(INVENTORY_LOG)
    with open(INVENTORY_LOG, "a", encoding="utf-8") as f:
        if header_needed:
            f.write("timestamp,item,qty,unit\n")
        f.write(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')},{item},{qty},{unit}\n")
