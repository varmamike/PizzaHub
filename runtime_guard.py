import sys
import subprocess

def main():
    # 1) Validera recept vs prices
    r = subprocess.run([sys.executable, "validate_pizzahub.py"])
    if r.returncode != 0:
        raise SystemExit(r.returncode)

    # 2) Enkel extra check: stoppa liter-enheter i hela projektet (recept)
    # (Bälte + hängslen om någon råkar lägga tillbaka liter)
    import os, json
    folder = "data/recept"
    for fn in os.listdir(folder):
        if not fn.endswith(".json"):
            continue
        path = os.path.join(folder, fn)
        data = json.load(open(path, "r", encoding="utf-8"))
        ings = data.get("ingredients", [])
        for ing in ings:
            unit = (ing.get("unit") or "").strip().lower()
            if unit in ("l", "liter", "dl", "cl", "ml"):
                raise SystemExit(f"❌ Otillåten volymenhet '{unit}' i {path}. Använd g eller kg.")

    print("✅ runtime_guard OK")

if __name__ == "__main__":
    main()
