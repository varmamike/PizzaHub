from datetime import datetime

def logga_lagerforandring(händelse, pizza=None, antal=None):
    tid = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    rad = f"[{tid}] Händelse: {händelse}"
    if pizza:
        rad += f", Pizza: {pizza}"
    if antal is not None:
        rad += f", Antal: {antal}"
    rad += "\n"
    with open("lager_logg.txt", "a", encoding="utf-8") as f:
        f.write(rad)