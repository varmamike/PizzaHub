# pdf_kostnad_export.py
# Skapar en PDF med pizzakostnader baserat på data/prices.csv och data/recept/*.json
# Inga gissningar: använder exakt priser + recept + yields.

import csv
import io
import json
import os
from dataclasses import dataclass
from typing import Dict, Any, Tuple, List

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm

RECIPES_DIR = "data/recept"
PRICES_PATH = "data/prices.csv"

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
    return innerpase + kuvert + pizzaetikett + (kartong / per_lada) + (kartongetikett / per_lada)


@dataclass
class Price:
    unit: str          # "kg" (vi tillåter bara kg för pris i denna export)
    price_per_unit: float
    currency: str


def _load_prices(path: str) -> Dict[str, Price]:
    prices: Dict[str, Price] = {}
    with open(path, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        for row in r:
            key = row["ingredient"].strip()
            unit = row["unit"].strip()
            ppu = float(str(row["price_per_unit"]).replace(",", "."))
            cur = row.get("currency", "SEK").strip() or "SEK"
            prices[key] = Price(unit=unit, price_per_unit=ppu, currency=cur)
    return prices


def _normalize_key(key: str) -> str:
    # "Pizzadeg 270g" -> "pizzadeg_270g", "Tomatsas Bas" -> "tomatsas_bas"
    k = key.lower().strip()
    k = k.replace("å", "a").replace("ä", "a").replace("ö", "o")
    k = k.replace(" ", "_")
    return k


def _recipe_path_for_key(key: str) -> str:
    # Vi antar att varje basreceptfil heter <key>.json i data/recept/
    normalized = _normalize_key(key)
    return os.path.join(RECIPES_DIR, f"{normalized}.json")


def _load_recipe_by_key(key: str) -> Dict[str, Any]:
    p = _recipe_path_for_key(key)
    if not os.path.exists(p):
        raise FileNotFoundError(f"Receptfil saknas för key='{key}': {p}")
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _to_kg(qty: float, unit: str) -> float:
    u = unit.lower().strip()
    if u == "kg":
        return qty
    if u == "g":
        return qty / 1000.0
    raise ValueError(f"Kan inte konvertera till kg: unit='{unit}'")


def _scale_factor(ref_qty: float, ref_unit: str, yields: float, yields_unit: str) -> float:
    ru = ref_unit.lower().strip()
    yu = (yields_unit or "").lower().strip()

    # fall: st -> st
    if ru == "st" and yu == "st":
        return ref_qty / float(yields)

    # fall: g/kg -> kg (yields i kg)
    if yu == "kg" and ru in ("g", "kg"):
        return _to_kg(ref_qty, ru) / float(yields)

    # fall: g/kg -> g (yields i g)
    if yu == "g" and ru in ("g", "kg"):
        # yields i gram
        yields_g = float(yields)
        ref_g = ref_qty if ru == "g" else ref_qty * 1000.0
        return ref_g / yields_g

    raise ValueError(
        f"Kan inte skala: ref {ref_qty} {ref_unit} mot yields {yields} {yields_unit}"
    )


def _calc_cost_for_ingredient(
    ing: Dict[str, Any],
    prices: Dict[str, Price],
    _memo: Dict[Tuple[str, float, str], float],
    _stack: Tuple[str, ...]
) -> float:
    # ing: {"key": "...", "qty": ..., "unit": ...}
    key = ing["key"]
    qty = float(ing["qty"])
    unit = ing["unit"]

    # Om detta key finns som råvara i prices.csv → räkna direkt
    if key in prices:
        pr = prices[key]
        if pr.unit.lower().strip() != "kg":
            raise ValueError(f"Pris-enhet måste vara kg i prices.csv för '{key}', men är '{pr.unit}'")
        kg = _to_kg(qty, unit)
        return kg * pr.price_per_unit

    # Annars: behandla som basrecept (receptfil med samma key)
    memo_key = (key, qty, unit)
    if memo_key in _memo:
        return _memo[memo_key]

    if key in _stack:
        raise ValueError(f"Rekursionsloop i basrecept: {' -> '.join(_stack + (key,))}")

    recipe = _load_recipe_by_key(key)
    if "yield_kg" in recipe:
        yields = float(recipe["yield_kg"])
        yields_unit = "kg"
    else:
        yields = float(recipe.get("yields") or recipe.get("yield_amount") or 1)
        yields_unit = recipe.get("unit") or recipe.get("yield_unit") or "st"

    factor = _scale_factor(qty, unit, yields, yields_unit)

    total = 0.0
    for sub in recipe.get("ingredients", []):
        sub_key = sub.get("key") or sub.get("name")
        sub_qty = sub.get("qty") or sub.get("amount")
        sub_unit = sub.get("unit", "g")
        if not sub_key or sub_qty is None:
            continue
        total += _calc_cost_for_ingredient(
            {"key": sub_key, "qty": float(sub_qty) * factor, "unit": sub_unit},
            prices,
            _memo,
            _stack + (key,)
        )

    _memo[memo_key] = total
    return total


def calculate_pizza_costs() -> List[Tuple[str, float]]:
    prices = _load_prices(PRICES_PATH)

    # lista bara type="pizza"
    pizzas: List[Tuple[str, str]] = []  # (name, filename)
    for fn in sorted(os.listdir(RECIPES_DIR)):
        if not fn.endswith(".json"):
            continue
        p = os.path.join(RECIPES_DIR, fn)
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        if (d.get("type") or "").lower().strip() == "pizza":
            pizzas.append((d.get("name", fn.replace(".json", "")), fn))

    results: List[Tuple[str, float]] = []
    memo: Dict[Tuple[str, float, str], float] = {}

    for name, fn in pizzas:
        path = os.path.join(RECIPES_DIR, fn)
        d = json.load(open(path, encoding="utf-8"))
        total = 0.0
        skip = False
        for ing in d.get("ingredients", []):
            key = ing.get("key") or ing.get("name")
            qty = ing.get("qty") or ing.get("amount")
            unit = ing.get("unit", "g")
            if not key or qty is None:
                skip = True
                break
            total += _calc_cost_for_ingredient(
                {"key": key, "qty": float(qty), "unit": unit},
                prices,
                memo,
                tuple()
            )
        if skip:
            continue
        results.append((name, round(total, 2)))

    # sortera dyrast först (lättare att läsa)
    results.sort(key=lambda x: x[1], reverse=True)
    return results


def build_costs_pdf_bytes(title: str = "Varma Pizza Hub – Kostnadsöversikt") -> bytes:
    rows = calculate_pizza_costs()

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4

    left = 18 * mm
    col2 = 90 * mm
    col3 = 130 * mm
    top = h - 18 * mm
    line_h = 7 * mm

    c.setFont("Helvetica-Bold", 14)
    c.drawString(left, top, title)

    c.setFont("Helvetica", 10)
    c.drawString(left, top - 10 * mm, "Källa: data/prices.csv + data/recept/*.json (type=pizza).")
    c.drawString(left, top - 16 * mm, "Alla recept och priser är viktbaserade (kg/g).")

    y = top - 28 * mm

    c.setFont("Helvetica-Bold", 10)
    c.drawString(left, y, "Pizza")
    c.drawRightString(col2, y, "Råvaror")
    c.drawRightString(col3, y, "Emballage")
    c.drawRightString(w - left, y, "Självkostnad")
    y -= 5 * mm

    c.setLineWidth(0.5)
    c.line(left, y, w - left, y)
    y -= 6 * mm

    c.setFont("Helvetica", 10)
    totals = []
    for name, raw_cost in rows:
        emb = emballagekostnad_per_pizza(name)
        total = raw_cost + emb
        totals.append(total)
        
        if y < 25 * mm:
            c.showPage()
            y = h - 20 * mm
            c.setFont("Helvetica-Bold", 10)
            c.drawString(left, y, "Pizza")
            c.drawRightString(col2, y, "Råvaror")
            c.drawRightString(col3, y, "Emballage")
            c.drawRightString(w - left, y, "Självkostnad")
            y -= 5 * mm
            c.line(left, y, w - left, y)
            y -= 6 * mm
            c.setFont("Helvetica", 10)

        c.drawString(left, y, name)
        c.drawRightString(col2, y, f"{raw_cost:.2f}")
        c.drawRightString(col3, y, f"{emb:.2f}")
        c.drawRightString(w - left, y, f"{total:.2f}")
        y -= line_h

    avg = round(sum(totals) / max(1, len(totals)), 2)
    y -= 4 * mm
    c.setFont("Helvetica-Bold", 11)
    c.drawString(left, y, f"Snitt självkostnad: {avg:.2f} kr/pizza")

    c.showPage()
    c.save()
    return buf.getvalue()
