#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import csv
import json
from datetime import datetime
from typing import Dict, Any, List, Tuple

import openpyxl
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm, cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer

RECEPT_DIR = "data/recept"
PRICES_CSV = "data/prices.csv"
EXPORT_DIR = "exports"

ALLOWED_UNITS = {"g", "kg"}

EXCLUDE_PIZZAS = {"Biodynamic Giardiniera"}
EXCLUDE_NAME_PREFIXES = ("Pizzadeg",)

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

def list_json(folder: str) -> List[str]:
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
    return name, float(qty), unit

def build_index(files: List[str]) -> Dict[str, str]:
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

def cost_item(name: str, qty: float, unit: str, prices: Dict[str, float]) -> float:
    if name not in prices:
        raise KeyError(f"Saknar pris för {name}")
    price = prices[name]

    # stöd för _g (pris per gram) annars pris per kg
    if name.endswith("_g"):
        if unit == "g":
            return qty * price
        if unit == "kg":
            return (qty * 1000.0) * price
        raise ValueError(f"Otillåten enhet: {unit}")

    kg = qty_to_kg(qty, unit)
    return kg * price

def calc_recipe_cost(name: str, recipe: Dict[str, Any], idx: Dict[str, str], prices: Dict[str, float], stack: List[str]):
    total = 0.0
    rows = []  # (ingredient, qty, unit, cost)

    for ing in recipe.get("ingredients") or []:
        nm, qty, unit = normalize_ing(ing)

        # basrecept? (tillåter "st" enhet för basrecept-referenser)
        if nm in idx:
            if nm in stack:
                raise ValueError("Rekursions-loop: " + " -> ".join(stack + [nm]))
            child = load_json(idx[nm])
            stack.append(nm)
            c_total, c_rows = calc_recipe_cost(nm, child, idx, prices, stack)
            stack.pop()
            total += c_total
            rows.extend(c_rows)
            continue

        # Råvara: validera enhet
        if unit not in ALLOWED_UNITS:
            raise ValueError(f"{name}: Otillåten enhet '{unit}' för '{nm}'")

        c = cost_item(nm, qty, unit, prices)
        total += c
        rows.append((nm, qty, unit, c))

    return total, rows

def autosize(ws):
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            v = "" if cell.value is None else str(cell.value)
            max_len = max(max_len, len(v))
        ws.column_dimensions[col_letter].width = min(max_len + 2, 45)

def main():
    os.makedirs(EXPORT_DIR, exist_ok=True)
    prices = load_prices(PRICES_CSV)
    files = list_json(RECEPT_DIR)
    idx = build_index(files)

    pizzas = []
    for fp in files:
        r = load_json(fp)
        if (r.get("type") or "").strip().lower() != "pizza":
            continue
        name = r.get("name") or os.path.splitext(os.path.basename(fp))[0]

        if name in EXCLUDE_PIZZAS:
            continue
        if name.startswith(EXCLUDE_NAME_PREFIXES):
            continue

        total, rows = calc_recipe_cost(name, r, idx, prices, stack=[name])
        pizzas.append((name, total, rows, fp))

    pizzas.sort(key=lambda x: x[0].lower())

    # --- CSV sammanställning ---
    stamp = datetime.now().strftime("%Y-%m-%d")
    out_csv = os.path.join(EXPORT_DIR, f"pizza_costs_{stamp}.csv")
    with open(out_csv, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Pizza", "Råvarukostnad (kr)"])
        for name, total, *_ in pizzas:
            w.writerow([name, round(total, 2)])

    # --- Excel detaljerad ---
    out_xlsx = os.path.join(EXPORT_DIR, f"pizza_costs_{stamp}.xlsx")
    wb = openpyxl.Workbook()

    # Sheet 1: Sammanställning
    ws = wb.active
    ws.title = "Sammanställning"
    ws.append(["🍕 Varma Pizza Hub – Kostnadsöversikt (råvaror)", stamp])
    ws.append([])
    ws.append(["Pizza", "Råvarukostnad (kr)"])

    totals = []
    for name, total, *_ in pizzas:
        totals.append(total)
        ws.append([name, round(total, 2)])

    ws.append([])
    avg = (sum(totals) / len(totals)) if totals else 0
    ws.append(["Genomsnitt", round(avg, 2)])

    autosize(ws)

    # Sheet 2+: en flik per pizza
    for name, total, rows, fp in pizzas:
        ws2 = wb.create_sheet(title=(name[:31]))
        ws2.append([name])
        ws2.append(["Fil", fp])
        ws2.append([])
        ws2.append(["Ingrediens", "Mängd", "Enhet", "Kostnad (kr)"])

        # summera per ingrediens
        from collections import defaultdict
        sum_cost = defaultdict(float)
        for nm, qty, unit, c in rows:
            sum_cost[nm] += c

        for nm in sorted(sum_cost.keys()):
            ws2.append([nm, "", "", round(sum_cost[nm], 2)])

        ws2.append([])
        ws2.append(["Total råvarukostnad", round(total, 2)])
        autosize(ws2)

    wb.save(out_xlsx)

    # --- PDF sammanställning ---
    out_pdf = os.path.join(EXPORT_DIR, f"pizza_costs_{stamp}.pdf")
    doc = SimpleDocTemplate(out_pdf, pagesize=A4, 
                            rightMargin=2*cm, leftMargin=2*cm,
                            topMargin=2*cm, bottomMargin=2*cm)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("Varma Pizza Hub - Kostnadsöversikt (råvaror)", styles["Title"]))
    story.append(Paragraph(f"Datum: {stamp}", styles["Normal"]))
    story.append(Spacer(1, 12))

    summary = [["Pizza", "Råvarukostnad (kr)"]]
    for name, total, *_ in pizzas:
        summary.append([name, f"{total:.2f}"])
    summary.append(["Genomsnitt", f"{avg:.2f}"])

    table = Table(summary, hAlign="LEFT")
    table.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#217A4A")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor("#f0f0f0")),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
    ]))
    story.append(table)
    story.append(Spacer(1, 20))

    for name, total, rows, fp in pizzas:
        story.append(Paragraph(name, styles["Heading2"]))
        from collections import defaultdict
        sum_cost = defaultdict(float)
        for nm, qty, unit, c in rows:
            sum_cost[nm] += c

        t = [["Ingrediens", "Kostnad (kr)"]]
        for nm in sorted(sum_cost.keys()):
            t.append([nm, f"{sum_cost[nm]:.2f}"])
        t.append(["Totalt", f"{total:.2f}"])

        tbl = Table(t, colWidths=[10*cm, 3*cm])
        tbl.setStyle(TableStyle([
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('BACKGROUND', (0, 0), (-1, 0), colors.whitesmoke),
            ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor("#f0f0f0")),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ]))
        story.append(tbl)
        story.append(Spacer(1, 12))

    doc.build(story)

    print("✅ Export klar:")
    print(" -", out_csv)
    print(" -", out_xlsx)
    print(" -", out_pdf)

if __name__ == "__main__":
    main()
