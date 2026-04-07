#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os, json

RECEPT_DIR = "data/recept"

# Byt dessa namn/nycklar om de förekommer i recepten:
REPLACE_MAP = {
    "Mozzarella": "humlanost_kg",
    "mozzarella": "humlanost_kg",
    "mozzarella_kg": "humlanost_kg",
}

def load_json(p):
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)

def save_json(p, data):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def fix_recipe(path):
    data = load_json(path)
    ings = data.get("ingredients", [])
    changed = 0

    for ing in ings:
        # stöd både name och key
        for field in ("name", "key"):
            if field in ing and isinstance(ing[field], str):
                old = ing[field].strip()
                if old in REPLACE_MAP:
                    ing[field] = REPLACE_MAP[old]
                    changed += 1

    if changed:
        save_json(path, data)

    return changed

def main():
    total_changes = 0
    touched = 0

    for fn in sorted(os.listdir(RECEPT_DIR)):
        if not fn.endswith(".json"):
            continue
        path = os.path.join(RECEPT_DIR, fn)
        c = fix_recipe(path)
        if c:
            touched += 1
            total_changes += c
            print(f"✅ {fn}: bytte {c} förekomster")

    if total_changes == 0:
        print("✅ Inga förekomster av Mozzarella/mozzarella hittades i recepten.")
    else:
        print(f"\n📌 Klart: {total_changes} byten i {touched} filer.")

if __name__ == "__main__":
    main()
