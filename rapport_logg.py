import json
from datetime import datetime

def logga_rapport(mottagare):
    loggfil = "data/rapport_logg.json"
    ny_post = {
        "mottagare": mottagare,
        "datum": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    try:
        with open(loggfil, "r") as f:
            logg = json.load(f)
    except FileNotFoundError:
        logg = []
    logg.append(ny_post)
    with open(loggfil, "w") as f:
        json.dump(logg, f, indent=2)