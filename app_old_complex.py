from flask import Flask, render_template, request, jsonify, send_file, abort, redirect, url_for
import json
import os
import datetime
import qrcode
import base64
from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from inventory import InventoryManager
from lager_logg import logga_lagerforandring
from fpdf import FPDF

app = Flask(__name__)
inventory = InventoryManager()

def las_lager():
    """Läs lagerdata från lager.json"""
    with open("lager.json", "r", encoding="utf-8") as f:
        return json.load(f)

def spara_lager(lager):
    """Spara lagerdata till lager.json"""
    with open("lager.json", "w", encoding="utf-8") as f:
        json.dump(lager, f, indent=4, ensure_ascii=False)

def minska_ravaror(ingredienser):
    """Minska råvaror i lagret baserat på kalkylerade ingredienser"""
    lager = las_lager()
    for namn, info in ingredienser.items():
        # Normalisera namn för att matcha lager.json struktur
        lager_namn = namn.lower()
        if lager_namn in lager['ingredienser']:
            lager['ingredienser'][lager_namn] -= info['total']
            # Se till att lagret inte blir negativt
            if lager['ingredienser'][lager_namn] < 0:
                lager['ingredienser'][lager_namn] = 0
    spara_lager(lager)
    logga_lagerforandring(f'Råvaror dragna vid kalkyl: {", ".join(ingredienser.keys())}')

def generera_etikett_pdf(receptfil):
    with open(f"recept/{receptfil}.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, f"Etikett - {data['namn']}", ln=True)
    pdf.set_font("Arial", "", 12)

    pdf.cell(0, 10, f"Datum: {datetime.datetime.now().strftime('%Y-%m-%d')}", ln=True)
    pdf.cell(0, 10, f"Batch: {datetime.datetime.now().strftime('%Y%m%d%H%M')}", ln=True)
    pdf.ln(10)

    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 10, "Ingredienser:", ln=True)
    pdf.set_font("Arial", "", 12)
    for ing in data["ingredienser"]:
        pdf.cell(0, 10, f"- {ing['namn']}: {ing['mängd']} {ing['enhet']}", ln=True)

    filnamn = f"etiketter/etikett_{receptfil}_{datetime.datetime.now().strftime('%Y%m%d%H%M')}.pdf"
    os.makedirs("etiketter", exist_ok=True)
    pdf.output(filnamn)
    return filnamn

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/inventory')
def inventory_page():
    """Display current inventory levels for ingredients and finished pizzas"""
    data = inventory._load_data()
    ingredients = data.get("ingredients", [])
    finished_pizzas = data.get("finished_pizzas", [])
    
    # Identify low stock items
    low_stock_ingredients = [ing for ing in ingredients if ing['stock'] <= ing.get('min_stock', 10)]
    low_stock_pizzas = [pizza for pizza in finished_pizzas if pizza['stock'] <= pizza.get('min_stock', 15)]
    
    return render_template('inventory_overview.html', 
                         ingredients=ingredients,
                         finished_pizzas=finished_pizzas,
                         low_stock_ingredients=low_stock_ingredients,
                         low_stock_pizzas=low_stock_pizzas)

@app.route("/lager")
def visa_lager():
    with open("lager.json", "r", encoding="utf-8") as f:
        lager = json.load(f)
    return render_template("lager.html", lager=lager)

@app.route('/lager/prognos')
def lager_prognos():
    with open('lager.json', 'r', encoding='utf-8') as f:
        lager = json.load(f)

    analys = {}
    for pizza, antal in lager.get('fardiga_pizzor', {}).items():
        if antal >= 20:
            status = "🟢 Tillräckligt lager"
        elif 5 <= antal < 20:
            status = "🟡 Snart slut – planera produktion"
        else:
            status = "🔴 Slut – åtgärd krävs"
        analys[pizza] = {"antal": antal, "status": status}

    return render_template('lager_prognos.html', analys=analys)

@app.route("/producera", methods=["POST"])
def producera_pizzor():
    receptnamn = request.form["recept"]
    antal = int(request.form["antal"])

    # Läs in recept
    with open(f"recept/{receptnamn}.json", "r", encoding="utf-8") as f:
        recept = json.load(f)

    # Läs in lager
    with open("lager.json", "r", encoding="utf-8") as f:
        lager = json.load(f)

    # Minska ingredienser
    for ingr in recept["ingredienser"]:
        namn = ingr["namn"]
        mangd = ingr["mängd"] * antal
        if namn in lager["ingredienser"]:
            lager["ingredienser"][namn] -= mangd
        # Ignorera ingredienser som inte finns i lagret istället för att skapa negativa värden

    # Öka antal färdiga pizzor - mappa receptnamn till korrekta lagernamn
    receptnamn_till_lagernamn = {
        "Pizza Margarita": "Margarita",
        "Pizza Hot Potato": "Hot Potato",
        "Pizza Beetroot & Leek": "Beetroot & Leek",
        "Pizza Carrot & Onion": "Carrot & Onion"
    }
    
    lager_namn = receptnamn_till_lagernamn.get(recept["namn"], recept["namn"])
    if lager_namn in lager["fardiga_pizzor"]:
        lager["fardiga_pizzor"][lager_namn] += antal
    else:
        lager["fardiga_pizzor"][lager_namn] = antal

    # Logga produktionen
    handling = "produktion"
    val_pizza = lager_namn
    logga_lagerforandring(handling.capitalize(), pizza=val_pizza, antal=antal)

    # Spara nytt lager
    with open("lager.json", "w", encoding="utf-8") as f:
        json.dump(lager, f, indent=4, ensure_ascii=False)

    return redirect("/lager")

@app.route("/producera", methods=["GET"])
def visa_produktionsform():
    return render_template("producera.html")

@app.route("/justera_lager", methods=["POST"])
def justera_lager():
    pizza = request.form["pizza"]
    antal = int(request.form["antal"])
    åtgärd = request.form["atgard"]

    with open("lager.json", "r", encoding="utf-8") as f:
        lager = json.load(f)

    if pizza not in lager["fardiga_pizzor"]:
        return f"❌ Pizzan {pizza} finns inte i lagret."

    val_pizza = pizza
    
    if åtgärd == "leverera" or åtgärd == "kassera":
        lager["fardiga_pizzor"][pizza] = max(0, lager["fardiga_pizzor"][pizza] - antal)
        handling = f"lagerjustering - {åtgärd}"
        logga_lagerforandring(handling.capitalize(), pizza=val_pizza, antal=antal)

    elif åtgärd == "sekunda":
        lager["fardiga_pizzor"][pizza] = max(0, lager["fardiga_pizzor"][pizza] - antal)
        if pizza in lager["sekunda_pizzor"]:
            lager["sekunda_pizzor"][pizza] += antal
        else:
            lager["sekunda_pizzor"][pizza] = antal
        handling = "lagerjustering - flytt till sekunda"
        logga_lagerforandring(handling.capitalize(), pizza=val_pizza, antal=antal)

    with open("lager.json", "w", encoding="utf-8") as f:
        json.dump(lager, f, indent=4, ensure_ascii=False)

    return redirect("/lager")

@app.route("/justera_lager", methods=["GET"])
def visa_justeringsform():
    return render_template("justera_lager.html")

@app.route('/sekunda')
def visa_sekunda():
    with open('lager.json', 'r', encoding='utf-8') as f:
        lager = json.load(f)

    sekunda_pizzor = lager.get('sekunda_pizzor', {})
    return render_template('sekunda.html', sekunda_pizzor=sekunda_pizzor)

@app.route("/logg")
def visa_logg():
    try:
        with open("lager_logg.txt", "r", encoding="utf-8") as f:
            loggtext = f.read()
    except FileNotFoundError:
        loggtext = "Ingen loggfil ännu."

    return f"<pre style='white-space: pre-wrap; font-family: monospace; background: #f0f0f0; padding: 2rem;'>{loggtext}</pre>"

@app.route("/etikett/pdf/<receptfil>")
def etikett_pdf(receptfil):
    try:
        pdf_path = generera_etikett_pdf(receptfil)
        return send_file(pdf_path, as_attachment=True)
    except Exception as e:
        return f"Något gick fel: {e}"

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

@app.route("/admin", methods=["GET", "POST"])
def admin():
    if request.method == "POST":
        lösen = request.form.get("lösenord")
        if lösen == "Varma123":
            return render_template("adminpanel.html")
        else:
            return "Fel lösenord", 403
    return render_template("admin_login.html")

@app.route("/exportera_logg")
def exportera_logg():
    return send_file("lager_logg.txt", as_attachment=True)

@app.route("/prisjustering", methods=["GET", "POST"])
def prisjustering():
    with open("data/priser.json", "r") as f:
        priser = json.load(f)
    if request.method == "POST":
        råvara = request.form["råvara"]
        nytt_pris = float(request.form["nytt_pris"])
        if råvara in priser:
            priser[råvara]["pris"] = nytt_pris
            with open("data/priser.json", "w") as f:
                json.dump(priser, f, indent=2)
            return redirect("/prisjustering")
    return render_template("prisjustering.html", priser=priser)

@app.route('/etikettark')
def etikettark():
    import os
    import json
    import qrcode
    from flask import render_template

    recept_dir = 'recept'
    pizzor = []
    for filename in os.listdir(recept_dir):
        if filename.startswith('pizza_') and filename.endswith('.json'):
            with open(os.path.join(recept_dir, filename), 'r') as f:
                data = json.load(f)
                qr_url = f"/visa-recept?receptfil={filename}"
                qr = qrcode.make(f"https://varmapizza.repl.co{qr_url}")
                qr_path = f"static/qr_{filename.replace('.json', '')}.png"
                qr.save(qr_path)
                pizzor.append({
                    'namn': data['namn'],
                    'qr_path': qr_path
                })
    return render_template('etikettark.html', pizzor=pizzor)

@app.route('/kalkyl')
def kalkyl():
    return render_template('kalkyl.html')

@app.route('/etikett')
def skapa_etikett():
    return render_template('skapa_etikett.html')

@app.route('/visa-recept')
def visa_recept():
    filnamn = request.args.get('fil')
    if not filnamn:
        return render_template('index.html')
    try:
        with open(f"recept/{filnamn}.json", encoding='utf-8') as f:
            recept = json.load(f)
        return render_template('visa_recept.html', recept=recept)
    except:
        return "Fel: Receptet kunde inte läsas."

@app.route('/etikett/<filnamn>')
def etikett(filnamn):
    try:
        with open(f"recept/{filnamn}.json", encoding='utf-8') as f:
            recept = json.load(f)
        batch = datetime.datetime.now().strftime("%Y%m%d")
        datum = datetime.datetime.now().strftime("%Y-%m-%d")
        qr_url = f"https://varma-pizza-hub.repl.co/visa-recept?fil={filnamn}"
        qr = qrcode.make(qr_url)
        buffer = BytesIO()
        qr.save(buffer, format="PNG")
        qr_b64 = base64.b64encode(buffer.getvalue()).decode("utf-8")
        return render_template('etikett.html', recept=recept, datum=datum, batch=batch, qr=qr_b64, filnamn=filnamn)
    except:
        return "Fel: Kunde inte generera etikett."

@app.route('/berakna-ingredienser', methods=['GET', 'POST'])
def berakna_ingredienser():
    ingredienser = {}
    receptfiler = [f for f in os.listdir("recept") if f.endswith(".json")]

    if request.method == 'POST':
        receptfil = request.form['receptfil']
        antal = int(request.form['antal'])

        with open(f"recept/{receptfil}", "r", encoding="utf-8") as f:
            recept = json.load(f)

        for ingr in recept["ingredienser"]:
            namn = ingr["namn"]
            mangd = ingr["mängd"]
            enhet = ingr["enhet"]
            total = round(mangd * antal, 2)

            ingredienser[namn] = {
                "total": total,
                "enhet": enhet
            }

        # Automatically reduce inventory after calculation
        minska_ravaror(ingredienser)
        
        return render_template("berakna_ingredienser.html",
                               ingredienser=ingredienser,
                               receptfil=receptfil,
                               antal=antal,
                               receptfiler=receptfiler)

    return render_template("berakna_ingredienser.html",
                           ingredienser=None,
                           receptfiler=receptfiler,
                           receptfil=None,
                           antal=None)

@app.route('/exportera-ingredienser', methods=['POST'])
def exportera_ingredienser():
    data = request.get_json()
    ingredienser = data['ingredienser']
    receptnamn = data['receptnamn']
    antal = data['antal']

    filename = f"ingredienser_{receptnamn}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    filepath = os.path.join("static", filename)

    doc = SimpleDocTemplate(filepath)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph(f"Ingredienser för {antal} st {receptnamn}", styles['Heading1']))
    story.append(Spacer(1, 12))

    for ingr in ingredienser:
        line = f"{ingr['namn']}: {ingr['total']} {ingr['enhet']}"
        story.append(Paragraph(line, styles['Normal']))
        story.append(Spacer(1, 6))

    doc.build(story)
    return jsonify({"pdf_url": url_for('static', filename=filename)})

@app.route('/minska-ravaror', methods=['POST'])
def minska_ravaror_route():
    """Route för att minska råvaror baserat på kalkylerade ingredienser"""
    data = request.get_json()
    ingredienser = {}
    
    # Konvertera från frontend format till vårt format
    for ingr in data['ingredienser']:
        ingredienser[ingr['namn']] = {
            'total': float(ingr['total']),
            'enhet': ingr['enhet']
        }
    
    minska_ravaror(ingredienser)
    return jsonify({"status": "success", "message": "Råvaror har dragits från lagret"})

@app.route('/statistik')
def statistik():
    return render_template('statistik.html')

@app.route('/berakna-resultat', methods=['POST'])
def berakna_resultat():
    filnamn = request.form["recept"]
    antal = int(request.form["antal"])

    try:
        with open(f"recept/{filnamn}.json", encoding="utf-8") as f:
            recept = json.load(f)
    except FileNotFoundError:
        return "Receptfilen hittades inte.", 404

    ingredienser = []
    total_kostnad = 0

    for item in recept["ingredienser"]:
        mängd = item["mängd"] * antal
        pris_per_enhet = item.get("pris_per_enhet", 0)
        kostnad = mängd * pris_per_enhet
        total_kostnad += kostnad

        ingredienser.append({
            "namn": item["namn"],
            "mängd": mängd,
            "enhet": item["enhet"],
            "pris_per_enhet": pris_per_enhet,
            "kostnad": round(kostnad, 2)
        })

    return render_template("berakna_resultat.html",
                           receptnamn=recept["namn"],
                           antal=antal,
                           ingredienser=ingredienser,
                           total_kostnad=round(total_kostnad, 2))



if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)