import os
import logging
import json
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash
import qrcode
from io import BytesIO
import base64
from inventory import InventoryManager
from email_handler import skicka_lågt_lager_varning, skicka_epost
from rapport_generator import skapa_rapport_pdf, skapa_enkel_rapport_pdf
from rapport_logg import logga_rapport
from qr_generator import skapa_qr

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "varma-pizza-hub-secret-key")

# Initialize inventory manager
inventory_manager = InventoryManager()

@app.route("/", methods=["GET", "POST"])
def startsida():
    resultat = ""
    if request.method == "POST":
        try:
            antal = int(request.form.get("antal", 0))
            if antal <= 0:
                resultat = "<p style='color:red;'>⚠️ Ange ett positivt heltal.</p>"
            else:
                deg = antal * 250  # gram per pizza
                sas = antal * 80   # gram per pizza
                resultat = f"""
                <p><b>Pizzadeg:</b> {deg} gram</p>
                <p><b>Tomatsås:</b> {sas} gram</p>
                """
        except:
            resultat = "<p style='color:red;'>⚠️ Ogiltigt värde.</p>"
    return render_template("startsida.html", resultat=resultat)

@app.route('/lager')
def index():
    """Display all ingredients with low stock alerts"""
    ingredients = inventory_manager.get_all_ingredients()
    search_query = request.args.get('search', '')
    
    if search_query:
        ingredients = [ing for ing in ingredients if search_query.lower() in ing['name'].lower()]
    
    # Add low stock indicators
    for ingredient in ingredients:
        ingredient['low_stock'] = ingredient['stock'] <= ingredient.get('min_stock', 10)
    
    return render_template('index.html', ingredients=ingredients, search_query=search_query)

@app.route('/send_low_stock_alert', methods=['POST'])
def send_low_stock_alert():
    """Send low stock alert email"""
    email = request.form.get('email', '').strip()
    
    if not email:
        flash('E-postadress är obligatorisk', 'error')
        return redirect(url_for('index'))
    
    # Get low stock ingredients
    low_stock_ingredients = inventory_manager.get_low_stock_ingredients()
    
    if not low_stock_ingredients:
        flash('Inga ingredienser har lågt lager för tillfället', 'info')
        return redirect(url_for('index'))
    
    # Send email
    success = skicka_lågt_lager_varning(email, low_stock_ingredients)
    
    if success:
        flash(f'Lågerlagervarning skickad till {email}', 'success')
    else:
        flash('Fel vid skickande av e-post. Kontrollera e-postinställningar.', 'error')
    
    return redirect(url_for('index'))

@app.route("/skicka-testmail")
def skicka_testmail():
    """Send a test email to verify email configuration"""
    success = skicka_epost("din@epost.se", "Test från Varma Pizza Hub", "Detta är ett testmail utan bilaga.")
    if success:
        return "E-post skickad framgångsrikt!"
    else:
        return "Fel vid skickande av e-post. Kontrollera e-postinställningar."

@app.route('/generate_report')
def generate_report():
    """Generate PDF inventory report"""
    try:
        # Ensure data directory exists
        os.makedirs('data/rapporter', exist_ok=True)
        
        # Generate comprehensive report
        success = skapa_rapport_pdf("data/rapporter/lagerrapport.pdf", inventory_manager)
        
        if success:
            flash('PDF-rapport genererad framgångsrikt', 'success')
            return redirect(url_for('download_report'))
        else:
            flash('Fel vid generering av PDF-rapport', 'error')
            return redirect(url_for('index'))
            
    except Exception as e:
        app.logger.error(f"Error generating report: {e}")
        flash('Fel vid generering av rapport', 'error')
        return redirect(url_for('index'))

@app.route('/download_report')
def download_report():
    """Download the generated PDF report"""
    from flask import send_file
    
    try:
        report_path = "data/rapporter/lagerrapport.pdf"
        if os.path.exists(report_path):
            return send_file(report_path, as_attachment=True, download_name='varma_pizzahub_lagerrapport.pdf')
        else:
            flash('Rapport finns inte. Generera en ny rapport först.', 'error')
            return redirect(url_for('index'))
    except Exception as e:
        app.logger.error(f"Error downloading report: {e}")
        flash('Fel vid nedladdning av rapport', 'error')
        return redirect(url_for('index'))

@app.route('/skicka-enkel-rapport')
def skicka_enkel_rapport():
    """Generate simple PDF report (original implementation)"""
    try:
        success = skapa_enkel_rapport_pdf("data/rapporter/enkel_rapport.pdf")
        if success:
            return "Enkel PDF-rapport genererad framgångsrikt!"
        else:
            return "Fel vid generering av enkel PDF-rapport."
    except Exception as e:
        app.logger.error(f"Error generating simple report: {e}")
        return "Fel vid generering av enkel rapport."

@app.route("/generera-rapport")
def generera_rapport():
    skapa_rapport_pdf()
    return "Rapport genererad!"

@app.route("/skicka-rapport")
def skicka_rapport():
    skapa_rapport_pdf()
    skicka_epost("din@epost.se", "Veckorapport – Varma Pizza Hub", 
                 "Här är veckans rapport i bifogad PDF.",
                 bifogad_fil="data/rapporter/rapport.pdf")
    logga_rapport("din@epost.se")
    return render_template('rapport_skickad.html', info="Rapport genererad och skickad!")

@app.route('/qr/<int:ingredient_id>')
def generate_qr(ingredient_id):
    """Generate QR code for an ingredient"""
    ingredient = inventory_manager.get_ingredient(ingredient_id)
    if not ingredient:
        flash('Ingrediens hittades inte', 'error')
        return redirect(url_for('index'))
    
    # Create QR code data with ingredient info
    qr_data = f"Ingrediens: {ingredient['name']}\nLager: {ingredient['stock']} {ingredient['unit']}\nMin lager: {ingredient.get('min_stock', 10)} {ingredient['unit']}"
    
    # Generate QR code
    qr_filename = f"ingredient_{ingredient_id}.png"
    skapa_qr(qr_data, qr_filename)
    
    flash(f'QR-kod genererad för {ingredient["name"]}', 'success')
    return redirect(url_for('index'))

@app.route("/generera-qr")
def generera_qr():
    skapa_qr("https://varmapizza.se/instruktioner/margherita", "margherita.png")
    return "QR-kod genererad!"

@app.route('/etikett/<int:ingredient_id>')
def print_label(ingredient_id):
    """Generate printable label for ingredient"""
    ingredient = inventory_manager.get_ingredient(ingredient_id)
    if not ingredient:
        flash('Ingrediens hittades inte', 'error')
        return redirect(url_for('index'))
    
    # Check if QR code exists
    qr_path = f"static/qr/ingredient_{ingredient_id}.png"
    qr_exists = os.path.exists(qr_path)
    
    # If QR doesn't exist, generate it
    if not qr_exists:
        qr_data = f"Ingrediens: {ingredient['name']}\nLager: {ingredient['stock']} {ingredient['unit']}\nMin lager: {ingredient.get('min_stock', 10)} {ingredient['unit']}"
        qr_filename = f"ingredient_{ingredient_id}.png"
        skapa_qr(qr_data, qr_filename)
        qr_exists = True
    
    current_date = datetime.now().strftime("%Y-%m-%d")
    
    return render_template('etikett.html', 
                         ingredient=ingredient, 
                         qr_exists=qr_exists, 
                         current_date=current_date)

@app.route("/etikett")
def etikett():
    return render_template("etikett.html")

@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")



@app.route("/logg")
def visa_logg():
    try:
        with open("data/rapport_logg.json") as f:
            logg = json.load(f)
    except:
        logg = []
    return render_template("logg.html", logg=logg)

@app.route("/visa-recept")
def visa_recept():
    filnamn = request.args.get("filnamn")
    if not filnamn:
        return render_template("visa_recept.html")
    try:
        with open(f"recept/{filnamn}", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        return f"<h2>Fel vid läsning: {e}</h2><p><a href='/visa-recept'>⬅ Tillbaka</a></p>"
    
    # Handle both old and new JSON formats
    portioner_info = f"<p><b>Portioner:</b> {data['portioner']}</p>" if 'portioner' in data else ""
    
    # Handle instructions - can be array or string
    if isinstance(data['instruktioner'], list):
        instruktioner_html = f"<ol>{''.join(f'<li>{steg}</li>' for steg in data['instruktioner'])}</ol>"
    else:
        instruktioner_html = f"<p>{data['instruktioner']}</p>"
    
    return f"""
    <html><body style='font-family:sans-serif;padding:2em;background:#f4f4f4;'>
    <h1 style='color:#2a4d3f;'>{data['namn']}</h1>
    {portioner_info}
    <h2>Ingredienser</h2>
    <ul>{"".join(f"<li>{i['mängd']} {i['enhet']} {i['namn']}</li>" for i in data['ingredienser'])}</ul>
    <h2>Instruktioner</h2>
    {instruktioner_html}
    <p><a href='/visa-recept'>⬅ Tillbaka</a> | <a href='/etikett/{filnamn}'>🏷️ Generera etikett</a></p>
    </body></html>
    """

@app.route("/etikett/<receptfil>")
def generera_etikett(receptfil):
    try:
        with open(f"recept/{receptfil}", encoding="utf-8") as f:
            data = json.load(f)
    except:
        return f"<h2>Receptet '{receptfil}' hittades inte.</h2>"

    # QR-kod för länk till recept
    qr_url = f"https://{request.host}/visa-recept?filnamn={receptfil}"
    img = qrcode.make(qr_url)
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    qr_data = base64.b64encode(buffer.getvalue()).decode("utf-8")

    # Generera datum och batchnummer
    idag = datetime.today().strftime("%Y-%m-%d")
    batch = "B" + datetime.today().strftime("%Y%m%d")

    return f"""
    <html><body style='font-family:sans-serif;padding:2em;background:#fff;'>
      <h1>🍕 Etikett för: {data['namn']}</h1>
      <p><b>Datum:</b> {idag}<br>
         <b>Batchnr:</b> {batch}</p>
      <p><b>Ingredienser:</b><br>{"<br>".join(f"- {i['namn']} ({i['mängd']} {i['enhet']})" for i in data['ingredienser'])}</p>
      <img src='data:image/png;base64,{qr_data}' alt='QR-kod' width='150'><br>
      <small>QR-länken går till receptet i systemet</small><br><br>
      <a href='/visa-recept?filnamn={receptfil}'>📖 Visa recept</a>
    </body></html>
    """

@app.route("/berakna-ingredienser")
def berakna_ingredienser():
    try:
        antal = int(request.args.get("antal", 0))
        if antal <= 0:
            return "<h2>⚠️ Ange ett positivt heltal i ?antal=</h2>"

        # Deg per pizza: ca 250g, så 1 kg deg = 4 pizzor
        deg_per_pizza_gram = 250
        tomatsas_per_pizza_gram = 80

        total_deg = antal * deg_per_pizza_gram  # i gram
        total_tomatsas = antal * tomatsas_per_pizza_gram  # i gram

        return f"""
        <html><body style='font-family:sans-serif;padding:2em;'>
        <h1>🧮 Ingrediensberäkning för {antal} pizzor</h1>
        <p><b>Pizzadeg behövs totalt:</b> {total_deg} gram</p>
        <p><b>Tomatsås behövs totalt:</b> {total_tomatsas} gram</p>
        <p><a href='/'>⬅ Tillbaka till startsidan</a></p>
        </body></html>
        """
    except Exception as e:
        return f"<h2>Fel: {e}</h2><p>Använd formatet <code>/berakna-ingredienser?antal=100</code></p>"

@app.route("/skapa-etikett", methods=["GET", "POST"])
def skapa_etikett():
    if request.method == "POST":
        produkt = request.form["produkt"]
        datum = request.form["datum"]
        lank = request.form["lank"]
        filnamn = produkt.lower().replace(" ", "_") + ".png"
        qr_path = f"/static/qr/{filnamn}"
        skapa_qr(lank, filnamn)
        return render_template("etikett_resultat.html", produkt=produkt, datum=datum, qr_path=qr_path)
    return render_template("skapa_etikett.html")

@app.route('/add', methods=['GET', 'POST'])
def add_ingredient():
    """Add a new ingredient to inventory"""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        unit = request.form.get('unit', '').strip()
        stock = request.form.get('stock', 0)
        min_stock = request.form.get('min_stock', 10)
        
        # Validation
        if not name:
            flash('Ingrediensnamn är obligatoriskt', 'error')
            return render_template('add_ingredient.html')
        
        if not unit:
            flash('Enhet är obligatorisk', 'error')
            return render_template('add_ingredient.html')
        
        try:
            stock = int(stock)
            min_stock = int(min_stock)
            if stock < 0 or min_stock < 0:
                raise ValueError()
        except ValueError:
            flash('Lagerantal och minsta lagerantal måste vara positiva heltal', 'error')
            return render_template('add_ingredient.html')
        
        # Check if ingredient already exists
        if inventory_manager.ingredient_exists(name):
            flash('En ingrediens med detta namn finns redan', 'error')
            return render_template('add_ingredient.html')
        
        # Add ingredient
        success = inventory_manager.add_ingredient(name, unit, stock, min_stock)
        if success:
            flash('Ingrediens har lagts till framgångsrikt', 'success')
            return redirect(url_for('index'))
        else:
            flash('Fel vid tillägg av ingrediens', 'error')
    
    return render_template('add_ingredient.html')

@app.route('/edit/<int:ingredient_id>', methods=['GET', 'POST'])
def edit_ingredient(ingredient_id):
    """Edit an existing ingredient"""
    ingredient = inventory_manager.get_ingredient(ingredient_id)
    if not ingredient:
        flash('Ingrediens hittades inte', 'error')
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        unit = request.form.get('unit', '').strip()
        stock = request.form.get('stock', 0)
        min_stock = request.form.get('min_stock', 10)
        
        # Validation
        if not name:
            flash('Ingrediensnamn är obligatoriskt', 'error')
            return render_template('edit_ingredient.html', ingredient=ingredient)
        
        if not unit:
            flash('Enhet är obligatorisk', 'error')
            return render_template('edit_ingredient.html', ingredient=ingredient)
        
        try:
            stock = int(stock)
            min_stock = int(min_stock)
            if stock < 0 or min_stock < 0:
                raise ValueError()
        except ValueError:
            flash('Lagerantal och minsta lagerantal måste vara positiva heltal', 'error')
            return render_template('edit_ingredient.html', ingredient=ingredient)
        
        # Check if name already exists for different ingredient
        if name != ingredient['name'] and inventory_manager.ingredient_exists(name):
            flash('En ingrediens med detta namn finns redan', 'error')
            return render_template('edit_ingredient.html', ingredient=ingredient)
        
        # Update ingredient
        success = inventory_manager.update_ingredient(ingredient_id, name, unit, stock, min_stock)
        if success:
            flash('Ingrediens har uppdaterats framgångsrikt', 'success')
            return redirect(url_for('index'))
        else:
            flash('Fel vid uppdatering av ingrediens', 'error')
    
    return render_template('edit_ingredient.html', ingredient=ingredient)

@app.route('/delete/<int:ingredient_id>', methods=['POST'])
def delete_ingredient(ingredient_id):
    """Delete an ingredient"""
    success = inventory_manager.delete_ingredient(ingredient_id)
    if success:
        flash('Ingrediens har tagits bort framgångsrikt', 'success')
    else:
        flash('Fel vid borttagning av ingrediens', 'error')
    
    return redirect(url_for('index'))

@app.route('/update_stock/<int:ingredient_id>', methods=['POST'])
def update_stock(ingredient_id):
    """Quick update stock level"""
    new_stock = request.form.get('stock', 0)
    
    try:
        new_stock = int(new_stock)
        if new_stock < 0:
            raise ValueError()
    except ValueError:
        flash('Lagerantal måste vara ett positivt heltal', 'error')
        return redirect(url_for('index'))
    
    success = inventory_manager.update_stock(ingredient_id, new_stock)
    if success:
        flash('Lagerantal har uppdaterats framgångsrikt', 'success')
    else:
        flash('Fel vid uppdatering av lagerantal', 'error')
    
    return redirect(url_for('index'))

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_server_error(e):
    return render_template('500.html'), 500
