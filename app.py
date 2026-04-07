from flask import Flask, render_template_string, render_template, jsonify, request, redirect, url_for, session, Response
import os
import json
import csv
from datetime import datetime
from collections import defaultdict
from cost_utils import load_prices, load_overhead, sum_overhead, overhead_per_pizza, compute_raw_cost, emballagekostnad_per_pizza
from pdf_kostnad_export import build_costs_pdf_bytes
from inventory_utils import adjust_inventory
from egenkontroll_blueprint import egenkontroll_bp
from personalliggare_clock import personalliggare_clock_bp
from datetime_utils import register_template_filters

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev_secret_key")
app.register_blueprint(egenkontroll_bp)
app.register_blueprint(personalliggare_clock_bp)
register_template_filters(app)

@app.before_request
def set_tablet_mode():
    t = request.args.get("tablet")
    if t is not None:
        session["tablet_mode"] = (t == "1")

@app.context_processor
def inject_tablet_mode():
    return {"tablet_mode": session.get("tablet_mode", False)}

# Load inventory data
def load_lager():
    try:
        with open('lager.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return {}

# Load recipe JSON
def load_recipe_json(receptfil):
    recipe_path = os.path.join(os.path.dirname(__file__), "data", "recept", f"{receptfil}.json")
    if not os.path.exists(recipe_path):
        return None
    try:
        with open(recipe_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return None

@app.route('/')
def dashboard():
    html = """
    <!DOCTYPE html>
    <html lang="sv">
    <head>
      <meta charset="UTF-8">
      <meta name="viewport" content="width=device-width, initial-scale=1">
      <title>Varma Pizza Hub – Dashboard</title>
      <style>
        body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #f6f8f7; }
        .wrap { max-width: 1000px; margin: 0 auto; padding: 20px; }
        h1 { color: #217A4A; margin-bottom: 24px; font-size: 28px; }
        .btn-grid { display: flex; flex-wrap: wrap; gap: 12px; }
        .btn { display: inline-block; padding: 18px 24px; border-radius: 12px; text-decoration: none; font-weight: 700; font-size: 16px; min-width: 180px; text-align: center; transition: transform 0.15s, opacity 0.15s; }
        .btn:hover { opacity: 0.9; transform: scale(1.03); }
        .btn-green { background: #217A4A; color: #fff; }
        .btn-orange { background: #f59e0b; color: #fff; }
        .btn-blue { background: #3b82f6; color: #fff; }
        .btn-teal { background: #14b8a6; color: #fff; }
        .section { border: 2px solid #217A4A; border-radius: 16px; padding: 20px; margin-bottom: 20px; background: #fff; }
        .section h2 { margin: 0 0 16px 0; font-size: 20px; color: #217A4A; border-bottom: 2px solid #e5e7eb; padding-bottom: 10px; }
        .section-kok { border-color: #3b82f6; }
        .section-kok h2 { color: #3b82f6; }
      </style>
    </head>
    <body>
      <div class="wrap">
        <h1>🍕 Varma Pizza Hub</h1>

        <!-- ============ KÖK / iPad ============ -->
        <div class="section section-kok">
          <h2>🍳 KÖK / iPad</h2>
          <div class="btn-grid">
            <a class="btn btn-blue" href="/kitchen">🍕 Kök (iPad)</a>
            <a class="btn btn-blue" href="/kitchen/liggare">🧾 Personalliggare (iPad)</a>
            <a class="btn btn-blue" href="/svinn/pizza">♻️ Rapportera svinn (pizza)</a>
            <a class="btn btn-blue" href="/egenkontroll">✅ Egenkontroll (HACCP)</a>
          </div>
        </div>

        <!-- ============ LEDNING / ADMIN ============ -->
        <div class="section">
          <h2>📊 LEDNING / ADMIN</h2>
          <div class="btn-grid">
            <a class="btn btn-orange" href="/ledning/personal">👥 Personlista (Ledning)</a>
            <a class="btn btn-green" href="/ledning/personalliggare">🧾 Personalliggare (Rapport)</a>
            <a class="btn btn-green" href="/ledning">📊 Ledning → Rapport</a>
            <a class="btn btn-green" href="/egenkontroll/passes">⚙️ Ändra passlista</a>
            <a class="btn btn-green" href="/visa-recept">📖 Visa recept</a>
            <a class="btn btn-green" href="/etikett">🏷️ Skapa etikett</a>
            <a class="btn btn-green" href="/lager/prognos">📦 Lager / prognos</a>
            <a class="btn btn-green" href="/kalkylator">💰 Kostnadskalkyl</a>
            <a class="btn btn-green" href="/statistik">📊 Statistik</a>
            <a class="btn btn-green" href="/svinn/rapport">♻️ Svinnrapport</a>
            <a class="btn btn-teal" href="/inventering/login">🧮 Inventering (uppstart)</a>
            <a class="btn btn-green" href="/admin">🛠️ Adminpanel</a>
          </div>
        </div>

        <p style="color:#666; margin-top:16px; font-size:14px;">Köket fyller i per arbetspass och signerar. Ledning hanterar personal och ser rapporter.</p>
      </div>
    </body>
    </html>
    """
    return render_template_string(html)

@app.route('/lager/prognos')
def lager_prognos():
    lager = load_lager()
    
    # Analyze stock levels for finished pizzas
    analys = {}
    pizzas = lager.get('fardiga_pizzor', {})
    
    for pizza, antal in pizzas.items():
        if antal >= 20:
            status = "🟢 Tillräckligt lager"
            css_class = "green"
        elif antal >= 5:
            status = "🟡 Snart slut – planera produktion"
            css_class = "yellow"
        else:
            status = "🔴 Slut – åtgärd krävs"
            css_class = "red"
        
        analys[pizza] = {
            'antal': antal,
            'status': status,
            'css_class': css_class
        }
    
    return render_template_string('''
        <!DOCTYPE html>
        <html lang="sv">
        <head>
            <meta charset="UTF-8">
            <title>Lagerprognos</title>
            <style>
                body { font-family: Arial, sans-serif; background: #1e1e1e; color: #f0f0f0; padding: 2rem; }
                h1 { color: #f4a261; }
                table { width: 100%; border-collapse: collapse; background: #2c2c2c; border-radius: 8px; overflow: hidden; }
                th, td { padding: 1rem; border-bottom: 1px solid #444; text-align: left; }
                th { background: #3a3a3a; color: #f4a261; }
                .green { color: #90ee90; }
                .yellow { color: #ffd700; }
                .red { color: #ff6b6b; }
                a { color: #f4a261; text-decoration: none; }
                a:hover { text-decoration: underline; }
            </style>
        </head>
        <body>
            <h1>📦 Lagerprognos och behovsanalys</h1>
            <table>
                <tr>
                    <th>Pizza</th>
                    <th>Antal i lager</th>
                    <th>Status</th>
                </tr>
                {% for pizza, info in analys.items() %}
                <tr>
                    <td>{{ pizza }}</td>
                    <td>{{ info.antal }}</td>
                    <td class="{{ info.css_class }}">{{ info.status }}</td>
                </tr>
                {% endfor %}
            </table>
            <br>
            <a href="/">⬅️ Tillbaka till dashboard</a>
        </body>
        </html>
    ''', analys=analys)

@app.route('/visa-recept')
def visa_recept():
    recept_dir = os.path.join(os.path.dirname(__file__), "data", "recept")
    recept_list = []
    if os.path.exists(recept_dir):
        for f in os.listdir(recept_dir):
            if f.endswith('.json'):
                recept_list.append(f.replace('.json', ''))
    
    return render_template_string('''
        <!DOCTYPE html>
        <html lang="sv">
        <head>
            <meta charset="UTF-8">
            <title>Recept</title>
            <style>
                body { font-family: Arial, sans-serif; background: #1e1e1e; color: #f0f0f0; padding: 2rem; }
                h1 { color: #f4a261; }
                .recept-list { list-style: none; padding: 0; }
                .recept-item { background: #2c2c2c; margin: 10px 0; padding: 15px; border-radius: 8px; }
                .recept-item a { color: #f0f0f0; text-decoration: none; display: block; }
                .recept-item:hover { background: #3a3a3a; }
                a { color: #f4a261; text-decoration: none; }
                a:hover { text-decoration: underline; }
            </style>
        </head>
        <body>
            <h1>📖 Pizza Recept</h1>
            <ul class="recept-list">
                {% for recept in recept_list %}
                <li class="recept-item">
                    <a href="/recept/{{ recept }}">{{ recept.replace('_', ' ').title() }}</a>
                </li>
                {% endfor %}
            </ul>
            <p><a href="/">⬅️ Tillbaka till dashboard</a></p>
        </body>
        </html>
    ''', recept_list=recept_list)

@app.route('/recept/<receptfil>')
def recept_detail(receptfil):
    recept = load_recipe_json(receptfil)
    if not recept:
        return render_template_string('''
            <!DOCTYPE html>
            <html lang="sv">
            <head>
                <meta charset="UTF-8">
                <title>Recept ej funnet</title>
                <style>
                    body { font-family: Arial, sans-serif; background: #1e1e1e; color: #f0f0f0; padding: 2rem; }
                    h1 { color: #f4a261; }
                    a { color: #f4a261; text-decoration: none; }
                </style>
            </head>
            <body>
                <h1>Recept hittades inte</h1>
                <a href="/visa-recept">⬅️ Tillbaka till recept</a>
            </body>
            </html>
        '''), 404
    
    return render_template_string('''
        <!DOCTYPE html>
        <html lang="sv">
        <head>
            <meta charset="UTF-8">
            <title>{{ recept.name }}</title>
            <style>
                body { font-family: Arial, sans-serif; background: #1e1e1e; color: #f0f0f0; padding: 2rem; }
                h1, h2 { color: #f4a261; }
                .section { background: #2c2c2c; padding: 1.5rem; border-radius: 8px; margin: 1rem 0; }
                table { width: 100%; border-collapse: collapse; }
                th, td { padding: 0.75rem; border-bottom: 1px solid #444; text-align: left; }
                th { background: #3a3a3a; color: #f4a261; }
                .cost-box { margin-top: 16px; padding: 12px; border: 1px solid #f4a261; border-radius: 8px; background: #2c2c2c; white-space: pre-line; }
                .cost-box strong { color: #f4a261; }
                a { color: #f4a261; text-decoration: none; }
                a:hover { text-decoration: underline; }
            </style>
        </head>
        <body>
            <h1>📖 {{ recept.name }}</h1>
            <p>Ger {{ recept.yields_pizzas }} pizzor</p>
            
            <div class="section">
                <h2>Ingredienser</h2>
                <table>
                    <tr><th>Ingrediens</th><th>Mängd</th><th>Enhet</th></tr>
                    {% for ing in recept.ingredients %}
                    {% set ing_name = ing.get('name') or ing.get('ingredient') or ing.get('key') or 'OKÄND' %}
                    {% set ing_qty  = ing.get('amount') or ing.get('qty') or ing.get('amount_g') or '' %}
                    {% set ing_unit = ing.get('unit') or ('g' if ing.get('amount_g') else '') %}
                    <tr>
                        <td>{{ ing_name.replace('_', ' ').title() }}</td>
                        <td style="text-align:right;">{{ ing_qty }}</td>
                        <td>{{ ing_unit }}</td>
                    </tr>
                    {% endfor %}
                </table>
            </div>
            
            <div class="cost-box">
                <strong>Live-kostnad</strong>
                <div id="costBox">Hämtar kostnad...</div>
            </div>
            
            <p><a href="/visa-recept">⬅️ Tillbaka till recept</a></p>
            
            <script>
                async function loadCost() {
                    try {
                        const res = await fetch("/kostnad/{{ receptfil }}");
                        const data = await res.json();
                        
                        if (data.error) {
                            document.getElementById("costBox").innerText = data.error;
                            return;
                        }
                        
                        let txt = `Råvaror/pizza: ${data.raw_cost_per_pizza} ${data.currency}\\n` +
                                  `Emballage/pizza: ${data.emballage_per_pizza} ${data.currency}\\n` +
                                  `Självkostnad/pizza: ${data.total_cost_per_pizza} ${data.currency}`;
                        
                        if (data.missing_prices && data.missing_prices.length > 0) {
                            txt += `\\n\\nSAKNAR PRIS: ` + data.missing_prices.join(", ");
                        }
                        
                        document.getElementById("costBox").innerText = txt;
                    } catch (e) {
                        document.getElementById("costBox").innerText = "Kunde inte hämta kostnad.";
                    }
                }
                loadCost();
            </script>
        </body>
        </html>
    ''', recept=recept, receptfil=receptfil)

@app.route('/admin')
def admin():
    return render_template_string('''
        <!DOCTYPE html>
        <html lang="sv">
        <head>
            <meta charset="UTF-8">
            <title>Adminpanel</title>
            <style>
                body { font-family: Arial, sans-serif; background: #1e1e1e; color: #f0f0f0; padding: 2rem; }
                h1 { color: #f4a261; }
                a { color: #f4a261; text-decoration: none; }
                a:hover { text-decoration: underline; }
            </style>
        </head>
        <body>
            <h1>🛠️ Adminpanel</h1>
            <p>Adminfunktionalitet kommer snart...</p>
            <a href="/">⬅️ Tillbaka till dashboard</a>
        </body>
        </html>
    ''')

def normalize_pizza_name(name):
    """Normalize pizza name to standard format with 'Pizza ' prefix."""
    name = name.strip()
    if name.lower().startswith('pizza '):
        base = name[6:].strip()
    else:
        base = name
    if base.lower() == 'bottnar med tomatsås':
        return 'Pizza Bottnar med Tomatsås'
    return f'Pizza {base}'

def get_all_pizzas_with_stock():
    """Get all pizzas from recipes merged with stock from lager.json."""
    import os
    import json
    
    lager = load_lager()
    fardiga = lager.get('fardiga_pizzor', {})
    
    pizzas = {}
    
    recept_dir = os.path.join(os.path.dirname(__file__), 'data', 'recept')
    if os.path.isdir(recept_dir):
        for fn in os.listdir(recept_dir):
            if fn.endswith('.json'):
                try:
                    with open(os.path.join(recept_dir, fn), 'r', encoding='utf-8') as f:
                        recipe = json.load(f)
                    if (recipe.get('type') or '').lower() == 'pizza':
                        raw_name = recipe.get('name') or fn.replace('.json', '').replace('_', ' ').title()
                        name = normalize_pizza_name(raw_name)
                        if name not in pizzas:
                            pizzas[name] = 0
                except:
                    pass
    
    for raw_name, antal in fardiga.items():
        name = normalize_pizza_name(raw_name)
        if isinstance(antal, dict):
            antal = antal.get('antal', 0)
        pizzas[name] = pizzas.get(name, 0) + antal
    
    return dict(sorted(pizzas.items()))

@app.route('/etikett')
@app.route('/etikett/<pizza_namn>')
def etikett(pizza_namn=None):
    pizzas = get_all_pizzas_with_stock()
    
    if pizza_namn and pizza_namn in pizzas:
        # Generate label for specific pizza
        antal = pizzas[pizza_namn]
        return render_template_string('''
            <!DOCTYPE html>
            <html lang="sv">
            <head>
                <meta charset="UTF-8">
                <title>Etikett - {{ pizza_namn }}</title>
                <style>
                    body { font-family: Arial, sans-serif; background: #1e1e1e; color: #f0f0f0; padding: 2rem; }
                    h1 { color: #f4a261; }
                    .label-container { background: #2c2c2c; padding: 2rem; border-radius: 8px; max-width: 400px; margin: 2rem auto; }
                    .label-header { text-align: center; border-bottom: 2px solid #f4a261; padding-bottom: 1rem; margin-bottom: 1rem; }
                    .label-content { line-height: 1.6; }
                    .qr-placeholder { background: #444; height: 100px; width: 100px; margin: 1rem auto; display: flex; align-items: center; justify-content: center; }
                    a { color: #f4a261; text-decoration: none; }
                    a:hover { text-decoration: underline; }
                </style>
            </head>
            <body>
                <h1>🏷️ Etikett för {{ pizza_namn }}</h1>
                <div class="label-container">
                    <div class="label-header">
                        <h2>{{ pizza_namn }}</h2>
                        <p>Varma Pizza Hub</p>
                    </div>
                    <div class="label-content">
                        <p><strong>Produkt:</strong> {{ pizza_namn }}</p>
                        <p><strong>Antal i lager:</strong> {{ antal }} st</p>
                        <p><strong>Datum:</strong> {{ datum }}</p>
                        <p><strong>Batch:</strong> {{ batch_id }}</p>
                    </div>
                    <div class="qr-placeholder">
                        QR-kod
                    </div>
                </div>
                <p><a href="/">⬅️ Tillbaka till dashboard</a></p>
            </body>
            </html>
        ''', pizza_namn=pizza_namn, antal=antal, datum=get_current_date(), batch_id=get_batch_id())
    else:
        # Show available pizzas for label generation
        return render_template_string('''
            <!DOCTYPE html>
            <html lang="sv">
            <head>
                <meta charset="UTF-8">
                <title>Skapa Etikett</title>
                <style>
                    body { font-family: Arial, sans-serif; background: #1e1e1e; color: #f0f0f0; padding: 2rem; }
                    h1 { color: #f4a261; }
                    .pizza-list { list-style: none; padding: 0; }
                    .pizza-item { background: #2c2c2c; margin: 10px 0; padding: 15px; border-radius: 8px; }
                    .pizza-item a { color: #f0f0f0; text-decoration: none; display: block; }
                    .pizza-item:hover { background: #3a3a3a; }
                    a { color: #f4a261; text-decoration: none; }
                    a:hover { text-decoration: underline; }
                </style>
            </head>
            <body>
                <h1>🏷️ Välj Pizza för Etikett</h1>
                <ul class="pizza-list">
                    {% for pizza, antal in pizzas.items() %}
                    <li class="pizza-item">
                        <a href="/etikett/{{ pizza }}">{{ pizza }} ({{ antal }} st i lager)</a>
                    </li>
                    {% endfor %}
                </ul>
                <p><a href="/">⬅️ Tillbaka till dashboard</a></p>
            </body>
            </html>
        ''', pizzas=pizzas)

def get_current_date():
    import datetime
    return datetime.datetime.now().strftime('%Y-%m-%d')

def get_batch_id():
    import datetime
    return datetime.datetime.now().strftime('%Y%m%d%H%M')

@app.route('/kalkylator')
def kalkylator():
    prices = load_prices()
    overhead = load_overhead()
    
    total_overhead_cost = sum_overhead(overhead)
    overhead_cost_per_pizza = overhead_per_pizza(overhead)
    pizzas_per_month = overhead.get('allocation', {}).get('pizzas_per_month', 8000)
    
    ingredient_breakdown = []
    for ing_key, ing_data in prices.items():
        ingredient_breakdown.append({
            'name': ing_key.replace('_', ' ').title(),
            'price': ing_data['price_per_unit'],
            'unit': ing_data['unit'],
            'currency': ing_data['currency']
        })
    
    return render_template_string('''
        <!DOCTYPE html>
        <html lang="sv">
        <head>
            <meta charset="UTF-8">
            <title>Kostnadskalkylator</title>
            <style>
                body { font-family: Arial, sans-serif; background: #1e1e1e; color: #f0f0f0; padding: 2rem; }
                h1, h2 { color: #f4a261; }
                .section { background: #2c2c2c; padding: 1.5rem; border-radius: 8px; margin: 1rem 0; }
                table { width: 100%; border-collapse: collapse; margin: 1rem 0; }
                th, td { padding: 0.75rem; border-bottom: 1px solid #444; text-align: left; }
                th { background: #3a3a3a; color: #f4a261; }
                .highlight { color: #90ee90; font-weight: bold; }
                .cost-summary { font-size: 1.2em; }
                a { color: #f4a261; text-decoration: none; }
                a:hover { text-decoration: underline; }
                .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 1rem; }
            </style>
        </head>
        <body>
            <h1>💰 Kostnadskalkylator</h1>
            
            <div class="grid">
                <div class="section">
                    <h2>📦 Ingredienspriser</h2>
                    <table>
                        <tr><th>Ingrediens</th><th>Pris</th><th>Enhet</th></tr>
                        {% for ing in ingredients %}
                        <tr>
                            <td>{{ ing.name }}</td>
                            <td>{{ "%.2f"|format(ing.price) }} {{ ing.currency }}</td>
                            <td>per {{ ing.unit }}</td>
                        </tr>
                        {% endfor %}
                    </table>
                </div>
                
                <div class="section">
                    <h2>🏢 Månatliga omkostnader</h2>
                    <table>
                        <tr><th>Kostnadstyp</th><th>Belopp</th></tr>
                        {% for name, amount in costs.items() %}
                        <tr>
                            <td>{{ name.replace('_', ' ').title() }}</td>
                            <td>{{ "{:,.0f}".format(amount) }} SEK</td>
                        </tr>
                        {% endfor %}
                        <tr style="border-top: 2px solid #f4a261;">
                            <td><strong>Totalt</strong></td>
                            <td class="highlight">{{ "{:,.0f}".format(total_overhead) }} SEK</td>
                        </tr>
                    </table>
                </div>
            </div>
            
            <div class="section cost-summary">
                <h2>📊 Kostnadsfördelning per pizza</h2>
                <p>Pizzor per månad: <strong>{{ "{:,}".format(pizzas_month) }}</strong></p>
                <p>Omkostnad per pizza: <span class="highlight">{{ "%.2f"|format(overhead_pizza) }} SEK</span></p>
            </div>
            
            <p><a href="/">⬅️ Tillbaka till dashboard</a> | <a href="/kostnader/pdf" target="_blank">📄 Kostnadsöversikt (PDF)</a></p>
        </body>
        </html>
    ''', ingredients=ingredient_breakdown, costs=overhead.get('costs', {}), 
        total_overhead=total_overhead_cost, pizzas_month=pizzas_per_month, 
        overhead_pizza=overhead_cost_per_pizza)

@app.route("/kostnad/<receptfil>")
def kostnad(receptfil):
    recept = load_recipe_json(receptfil)
    if not recept:
        return jsonify({"error": "Recept hittades inte"}), 404

    ingredients = recept.get("ingredients", [])
    price_profile = recept.get("price_profile", "standard")
    pizzas_in_batch = recept.get("yields_pizzas", 1)
    try:
        pizzas_in_batch = float(pizzas_in_batch)
    except Exception:
        pizzas_in_batch = 1.0
    if pizzas_in_batch <= 0:
        pizzas_in_batch = 1.0

    prices = load_prices(profile=price_profile)
    overhead = load_overhead()

    raw_total_batch, missing, breakdown, bases = compute_raw_cost(ingredients, prices)
    raw_per_pizza = raw_total_batch / pizzas_in_batch
    
    pizza_name = recept.get("name", receptfil.replace(".json", "").replace("_", " ").title())
    emballage_per_pizza_cost = emballagekostnad_per_pizza(pizza_name)
    
    total_per_pizza = raw_per_pizza + emballage_per_pizza_cost

    return jsonify({
        "recept": recept.get("name", receptfil),
        "price_profile": price_profile,
        "currency": "SEK",
        "raw_cost_per_pizza": round(raw_per_pizza, 2),
        "emballage_per_pizza": round(emballage_per_pizza_cost, 2),
        "total_cost_per_pizza": round(total_per_pizza, 2),
        "missing_prices": missing,
        "breakdown": breakdown,
        "bases": bases
    })

@app.route('/statistik')
def statistik():
    return render_template_string('''
        <!DOCTYPE html>
        <html lang="sv">
        <head>
            <meta charset="UTF-8">
            <title>Statistik</title>
            <style>
                body { font-family: Arial, sans-serif; background: #1e1e1e; color: #f0f0f0; padding: 2rem; }
                h1 { color: #f4a261; }
                a { color: #f4a261; text-decoration: none; }
                a:hover { text-decoration: underline; }
            </style>
        </head>
        <body>
            <h1>📊 Statistik</h1>
            <p>Statistikfunktionalitet kommer snart...</p>
            <a href="/">⬅️ Tillbaka till dashboard</a>
        </body>
        </html>
    ''')

SVINN_JSONL = os.path.join(os.path.dirname(__file__), "data", "svinn_logg.jsonl")

def get_all_rawara_keys():
    """Get all ingredient keys from prices.csv."""
    prices = load_prices()
    return sorted(prices.keys())

def get_all_pizza_names():
    """Get all pizza names from recipes."""
    pizzas = []
    recept_dir = os.path.join(os.path.dirname(__file__), 'data', 'recept')
    if os.path.isdir(recept_dir):
        for fn in os.listdir(recept_dir):
            if fn.endswith('.json'):
                try:
                    with open(os.path.join(recept_dir, fn), 'r', encoding='utf-8') as f:
                        recipe = json.load(f)
                    if (recipe.get('type') or '').lower() == 'pizza':
                        name = recipe.get('name') or fn.replace('.json', '').replace('_', ' ').title()
                        pizzas.append(normalize_pizza_name(name))
                except:
                    pass
    return sorted(set(pizzas))

def _append_svinn_log(entry):
    """Append a waste entry to JSONL log."""
    os.makedirs("data", exist_ok=True)
    with open(SVINN_JSONL, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")

def _read_all_svinn():
    """Read all waste entries from JSONL log."""
    if not os.path.exists(SVINN_JSONL):
        return []
    rows = []
    with open(SVINN_JSONL, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except:
                    pass
    return rows

def _read_recent_svinn(n=20):
    rows = _read_all_svinn()
    rows = rows[-n:][::-1]
    for x in rows:
        try:
            x["cost_sek_display"] = f'{float(x.get("cost_sek", 0)):.2f}'.replace(".", ",")
        except:
            x["cost_sek_display"] = "0,00"
    return rows

def _calculate_rawara_cost(key, qty, unit):
    """Calculate cost for raw ingredient."""
    prices = load_prices()
    if key not in prices:
        return None, f"Saknar pris för '{key}'"
    
    price_row = prices[key]
    price_per_unit = float(price_row.get("price_per_unit", 0))
    price_unit = price_row.get("unit", "kg")
    
    qty = float(qty)
    if unit == "g" and price_unit == "kg":
        qty = qty / 1000.0
    elif unit == "kg" and price_unit == "g":
        qty = qty * 1000.0
    
    cost = qty * price_per_unit
    return cost, None

def _calculate_pizza_cost(pizza_name):
    """Calculate cost for a pizza using cost_utils. Returns (cost, error)."""
    from cost_utils import load_prices, compute_raw_cost
    
    recept_dir = os.path.join(os.path.dirname(__file__), 'data', 'recept')
    for fn in os.listdir(recept_dir):
        if fn.endswith('.json'):
            try:
                with open(os.path.join(recept_dir, fn), 'r', encoding='utf-8') as f:
                    recipe = json.load(f)
                if (recipe.get('type') or '').lower() == 'pizza':
                    name = recipe.get('name') or fn.replace('.json', '').replace('_', ' ').title()
                    if normalize_pizza_name(name) == pizza_name:
                        ingredients = recipe.get("ingredients", [])
                        if not ingredients:
                            return None, f"Receptet '{pizza_name}' saknar ingredienser"
                        prices = load_prices()
                        total_cost, missing, breakdown, bases = compute_raw_cost(ingredients, prices)
                        if missing:
                            return None, f"Saknar pris för: {', '.join(missing[:3])}"
                        if total_cost <= 0:
                            return None, f"Kan inte beräkna kostnad för '{pizza_name}'"
                        return total_cost, None
            except Exception as e:
                pass
    return None, f"Hittar inte receptet för '{pizza_name}'"

def _update_pizza_stock(pizza_name, antal):
    """Decrease pizza stock in lager.json. Returns error if would go negative."""
    lager = load_lager()
    fardiga = lager.get('fardiga_pizzor', {})
    
    current = fardiga.get(pizza_name, 0)
    if isinstance(current, dict):
        current = current.get('antal', 0)
    
    new_antal = current - antal
    if new_antal < 0:
        return f"Kan inte minska {pizza_name} med {antal} st - bara {current} st i lager"
    
    fardiga[pizza_name] = new_antal
    lager['fardiga_pizzor'] = fardiga
    
    with open('lager.json', 'w', encoding='utf-8') as f:
        json.dump(lager, f, indent=4, ensure_ascii=False)
    
    return None

def _to_grams(qty, unit):
    qty = float(qty)
    if unit == "g":
        return qty
    if unit == "kg":
        return qty * 1000.0
    return None

def _estimate_cost_for_item(item_name, qty, unit):
    qty = float(qty)

    if unit == "pcs":
        try:
            from cost_utils import cost_per_pizza_sek
            return qty * float(cost_per_pizza_sek(item_name))
        except Exception:
            return 0.0

    try:
        from cost_utils import cost_per_gram_component_sek
        grams = _to_grams(qty, unit)
        if grams is None:
            return 0.0
        return float(grams) * float(cost_per_gram_component_sek(item_name))
    except Exception:
        return 0.0

@app.route('/svinn')
def svinn():
    return render_template_string('''
        <!DOCTYPE html>
        <html lang="sv">
        <head>
            <meta charset="UTF-8">
            <title>Svinn – Varma Pizza Hub</title>
            <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
            <style>
                .svinn-menu { display: flex; gap: 20px; flex-wrap: wrap; margin: 24px 0; }
                .svinn-card { background: #2c2c2c; padding: 24px; border-radius: 8px; text-align: center; min-width: 200px; }
                .svinn-card:hover { background: #3a3a3a; transform: scale(1.02); transition: all 0.2s; }
                .svinn-card a { color: #f0f0f0; text-decoration: none; display: block; }
                .emoji { font-size: 2.5em; margin-bottom: 12px; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>Svinn</h1>
                <div class="svinn-menu">
                    <div class="svinn-card">
                        <a href="/svinn/ravara">
                            <div class="emoji">🥕</div>
                            <div>Rapportera svinn (råvara)</div>
                        </a>
                    </div>
                    <div class="svinn-card">
                        <a href="/svinn/pizza">
                            <div class="emoji">🍕</div>
                            <div>Rapportera svinn (pizza)</div>
                        </a>
                    </div>
                    <div class="svinn-card">
                        <a href="/svinn/rapport">
                            <div class="emoji">📊</div>
                            <div>Svinnrapport</div>
                        </a>
                    </div>
                </div>
                <h2>Senaste poster</h2>
                <table>
                    <tr><th>Tid</th><th>Typ</th><th>Produkt</th><th>Mängd</th><th>Orsak</th><th>Kostnad</th></tr>
                    {% for r in recent %}
                    <tr>
                        <td>{{ r.timestamp }}</td>
                        <td>{{ r.type }}</td>
                        <td>{{ r.item }}</td>
                        <td>{{ r.qty }} {{ r.unit }}</td>
                        <td>{{ r.reason }}</td>
                        <td>{{ r.cost_sek_display }} kr</td>
                    </tr>
                    {% endfor %}
                </table>
                <p><a href="/">Tillbaka till dashboard</a></p>
            </div>
        </body>
        </html>
    ''', recent=_read_recent_svinn(20))

@app.route('/svinn/ravara', methods=['GET', 'POST'])
def svinn_ravara():
    msg = ""
    error = ""
    rawara_keys = get_all_rawara_keys()
    
    if request.method == "POST":
        item = request.form.get("item", "").strip()
        qty = request.form.get("qty", "0")
        unit = request.form.get("unit", "kg")
        reason = request.form.get("reason", "")
        comment = request.form.get("comment", "").strip()
        
        cost, err = _calculate_rawara_cost(item, qty, unit)
        if err:
            error = err
        else:
            entry = {
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "date": datetime.now().strftime("%Y-%m-%d"),
                "type": "ravara",
                "item": item,
                "qty": float(qty),
                "unit": unit,
                "reason": reason,
                "comment": comment,
                "cost_sek": round(cost, 2)
            }
            _append_svinn_log(entry)
            msg = f"Sparat: {qty} {unit} {item} = {cost:.2f} kr"
    
    return render_template_string('''
        <!DOCTYPE html>
        <html lang="sv">
        <head>
            <meta charset="UTF-8">
            <title>Svinn Råvara – Varma Pizza Hub</title>
            <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
        </head>
        <body>
            <div class="container">
                <h1>Rapportera svinn (råvara)</h1>
                {% if error %}<p style="color: #ff6b6b; font-weight: bold;">{{ error }}</p>{% endif %}
                {% if msg %}<p style="color: #90ee90; font-weight: bold;">{{ msg }}</p>{% endif %}
                <form method="post">
                    <label>Råvara</label><br>
                    <select name="item" required>
                        {% for k in rawara_keys %}
                        <option value="{{ k }}">{{ k }}</option>
                        {% endfor %}
                    </select><br><br>
                    
                    <label>Mängd</label><br>
                    <input type="number" step="0.001" name="qty" required>
                    <select name="unit">
                        <option value="kg">kg</option>
                        <option value="g">g</option>
                    </select><br><br>
                    
                    <label>Orsak</label><br>
                    <select name="reason" required>
                        <option value="För gammal">För gammal</option>
                        <option value="Kvalitetsbrist">Kvalitetsbrist</option>
                        <option value="Temperaturfel">Temperaturfel</option>
                        <option value="Spilld">Spilld</option>
                        <option value="Annat">Annat</option>
                    </select><br><br>
                    
                    <label>Kommentar (valfri)</label><br>
                    <input type="text" name="comment" placeholder="t.ex. glömd i kylen"><br><br>
                    
                    <button type="submit">Spara svinn</button>
                </form>
                <p><a href="/svinn">Tillbaka till svinn</a></p>
            </div>
        </body>
        </html>
    ''', rawara_keys=rawara_keys, msg=msg, error=error)

@app.route('/svinn/pizza', methods=['GET', 'POST'])
def svinn_pizza():
    msg = ""
    error = ""
    pizza_names = get_all_pizza_names()
    
    if request.method == "POST":
        item = request.form.get("item", "").strip()
        antal = int(request.form.get("antal", "0"))
        reason = request.form.get("reason", "")
        comment = request.form.get("comment", "").strip()
        
        cost_per, err = _calculate_pizza_cost(item)
        if err:
            error = err
        else:
            stock_err = _update_pizza_stock(item, antal)
            if stock_err:
                error = stock_err
            else:
                total_cost = cost_per * antal
                entry = {
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "date": datetime.now().strftime("%Y-%m-%d"),
                    "type": "pizza",
                    "item": item,
                    "qty": antal,
                    "unit": "st",
                    "reason": reason,
                    "comment": comment,
                    "cost_sek": round(total_cost, 2)
                }
                _append_svinn_log(entry)
                msg = f"Sparat: {antal} st {item} = {total_cost:.2f} kr"
    
    return render_template_string('''
        <!DOCTYPE html>
        <html lang="sv">
        <head>
            <meta charset="UTF-8">
            <title>Svinn Pizza – Varma Pizza Hub</title>
            <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
        </head>
        <body>
            <div class="container">
                <h1>Rapportera svinn (pizza)</h1>
                {% if error %}<p style="color: #ff6b6b; font-weight: bold;">{{ error }}</p>{% endif %}
                {% if msg %}<p style="color: #90ee90; font-weight: bold;">{{ msg }}</p>{% endif %}
                <form method="post">
                    <label>Pizza</label><br>
                    <select name="item" required>
                        {% for p in pizza_names %}
                        <option value="{{ p }}">{{ p }}</option>
                        {% endfor %}
                    </select><br><br>
                    
                    <label>Antal</label><br>
                    <input type="number" min="1" name="antal" required><br><br>
                    
                    <label>Orsak</label><br>
                    <select name="reason" required>
                        <option value="För gammal">För gammal</option>
                        <option value="Överproduktion">Överproduktion</option>
                        <option value="Produktionsfel">Produktionsfel</option>
                        <option value="Kvalitetsbrist">Kvalitetsbrist</option>
                        <option value="Temperaturfel">Temperaturfel</option>
                        <option value="Annat">Annat</option>
                    </select><br><br>
                    
                    <label>Kommentar (valfri)</label><br>
                    <input type="text" name="comment" placeholder="t.ex. bränd"><br><br>
                    
                    <button type="submit">Spara svinn</button>
                </form>
                <p><a href="/svinn">Tillbaka till svinn</a></p>
            </div>
        </body>
        </html>
    ''', pizza_names=pizza_names, msg=msg, error=error)

@app.route('/svinn/kok', methods=['GET', 'POST'])
def svinn_kok():
    msg = ""
    error = ""
    pizza_names = get_all_pizza_names()
    
    hour = datetime.now().hour
    if hour < 10:
        current_pass = "Morgon"
    elif hour < 14:
        current_pass = "Förmiddag"
    elif hour < 18:
        current_pass = "Eftermiddag"
    else:
        current_pass = "Kväll"
    
    if request.method == "POST":
        item = request.form.get("item", "").strip()
        antal_str = request.form.get("antal", "0")
        reason = request.form.get("reason", "")
        comment = request.form.get("comment", "").strip()
        signatur = request.form.get("signatur", "").strip()
        pass_id = request.form.get("pass_id", "Arbetspass").strip()
        
        try:
            antal = int(antal_str)
        except:
            antal = 0
        
        if not item:
            error = "Välj en pizza"
        elif antal <= 0:
            error = "Antal måste vara minst 1"
        elif not signatur:
            error = "Signatur är obligatorisk"
        else:
            cost_per, err = _calculate_pizza_cost(item)
            if err:
                error = err
            else:
                stock_err = _update_pizza_stock(item, antal)
                if stock_err:
                    error = stock_err
                else:
                    total_cost = cost_per * antal
                    entry = {
                        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "date": datetime.now().strftime("%Y-%m-%d"),
                        "type": "pizza",
                        "item": item,
                        "qty": antal,
                        "unit": "st",
                        "reason": reason,
                        "comment": comment,
                        "cost_sek": round(total_cost, 2),
                        "pass": current_pass,
                        "pass_id": pass_id,
                        "signatur": signatur
                    }
                    _append_svinn_log(entry)
                    msg = f"Svinn sparat: {antal} st {item} ({total_cost:.2f} kr). Signerat av {signatur}."
    
    return render_template_string('''
        <!doctype html>
        <html lang="sv">
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <title>Rapportera Svinn – Kök</title>
            <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
            <script src="{{ url_for('static', filename='i18n.js') }}"></script>
            <style>
                body{font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif;margin:0;background:#f6f8f7;color:#111}
                header{background:#c0392b;color:#fff;padding:16px 18px}
                h1{margin:0;font-size:20px}
                .wrap{max-width:600px;margin:0 auto;padding:16px}
                .card{background:#fff;border:1px solid #e6ece8;border-radius:12px;padding:16px;margin:12px 0}
                label{font-weight:600;display:block;margin-bottom:6px}
                input,select,textarea{font-size:18px;width:100%;padding:14px;border:1px solid #cfd8d3;border-radius:10px;box-sizing:border-box;margin-bottom:12px}
                .btn{background:#c0392b;border:none;color:#fff;padding:16px;border-radius:12px;font-weight:700;width:100%;font-size:18px;cursor:pointer}
                .btn:active{transform:scale(0.99)}
                .btn-secondary{background:#fdecea;color:#c0392b;border:2px solid #c0392b}
                .flash{border-radius:10px;padding:12px;margin:12px 0}
                .flash.success{background:#e9f7ef;border:1px solid #bfe6cd;color:#0f5d33}
                .flash.error{background:#fff0f0;border:1px solid #f3b3b3;color:#c00}
                a{color:#217A4A;text-decoration:none;font-weight:600}
                .pass-badge{display:inline-block;background:#f0f0f0;padding:6px 12px;border-radius:8px;font-weight:600}
            </style>
        </head>
        <body>
            <header>
                <h1>🗑️ <span data-i18n="waste.title">Rapportera svinn</span></h1>
            </header>
            <div class="wrap">
                <div class="card">
                    <span class="pass-badge"><span data-i18n="kitchen.pass_label">Pass</span>: {{ current_pass }}</span>
                </div>
                
                {% if error %}<div class="flash error">{{ error }}</div>{% endif %}
                {% if msg %}<div class="flash success">{{ msg }}</div>{% endif %}
                
                <form method="post">
                    <div class="card">
                        <label data-i18n="waste.pizza">Pizza</label>
                        <select name="item" required>
                            {% for p in pizza_names %}
                            <option value="{{ p }}">{{ p }}</option>
                            {% endfor %}
                        </select>
                        
                        <label data-i18n="waste.quantity">Antal</label>
                        <input type="number" name="antal" min="1" value="1" required>
                        
                        <label data-i18n="waste.reason">Orsak</label>
                        <select name="reason" required>
                            <option value="Bränd" data-i18n="waste.reason_burned">Bränd</option>
                            <option value="Skada / Trasig" data-i18n="waste.reason_damaged">Skada / Trasig</option>
                            <option value="Fel topping" data-i18n="waste.reason_wrong_topping">Fel topping</option>
                            <option value="Kvalitet" data-i18n="waste.reason_quality">Kvalitet</option>
                            <option value="För gammal" data-i18n="waste.reason_too_old">För gammal</option>
                            <option value="Annat" data-i18n="waste.reason_other">Annat</option>
                        </select>
                        
                        <label data-i18n="waste.comment">Kommentar (valfri)</label>
                        <input type="text" name="comment" data-i18n-placeholder="waste.comment_placeholder" placeholder="t.ex. bränd, tappad">
                        
                        <label data-i18n="waste.signature">Signatur (ditt namn)</label>
                        <input type="text" name="signatur" data-i18n-placeholder="waste.signature_placeholder" placeholder="Skriv ditt namn" required>
                        
                        <label>Pass</label>
                        <select name="pass_id">
                            <option value="Arbetspass" selected>Arbetspass (standard)</option>
                            <option value="Morgon">Morgon</option>
                            <option value="Förmiddag">Förmiddag</option>
                            <option value="Eftermiddag">Eftermiddag</option>
                            <option value="Kväll">Kväll</option>
                            <option value="Extra">Extra</option>
                        </select>
                    </div>
                    
                    <div class="card">
                        <button class="btn" type="submit" data-i18n="waste.report_waste">🗑️ Registrera svinn</button>
                    </div>
                </form>
                
                {% if msg %}
                <div class="card">
                    <a href="/svinn/kok"><button class="btn btn-secondary" type="button">+ Rapportera fler</button></a>
                </div>
                {% endif %}
                
                <div class="card">
                    <a href="/egenkontroll" data-i18n="waste.back_kitchen">← Tillbaka till Kök/iPad</a> · <a href="/">Dashboard</a>
                </div>
            </div>
        </body>
        </html>
    ''', pizza_names=pizza_names, msg=msg, error=error, current_pass=current_pass)

def _to_float(x, default=0.0):
    try:
        return float(str(x).replace(",", "."))
    except:
        return default

def _filter_svinn_by_days(rows, days):
    """Filter svinn entries to last N days."""
    from datetime import datetime, timedelta
    cutoff = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
    return [r for r in rows if r.get("date", "") >= cutoff]

def _aggregate_svinn(rows):
    """Aggregate svinn data by type, item, reason."""
    rawara_totals = defaultdict(lambda: {"qty": 0, "cost": 0})
    pizza_totals = defaultdict(lambda: {"qty": 0, "cost": 0})
    
    for r in rows:
        item = r.get("item", "")
        qty = float(r.get("qty", 0))
        cost = float(r.get("cost_sek", 0))
        
        if r.get("type") == "pizza":
            pizza_totals[item]["qty"] += qty
            pizza_totals[item]["cost"] += cost
        else:
            rawara_totals[item]["qty"] += qty
            rawara_totals[item]["cost"] += cost
    
    return dict(rawara_totals), dict(pizza_totals)

@app.route("/svinn/rapport")
def svinn_rapport():
    rows = _read_all_svinn()
    period = request.args.get("period", "30")
    
    try:
        days = int(period)
    except:
        days = 30
    
    filtered = _filter_svinn_by_days(rows, days)
    rawara, pizza = _aggregate_svinn(filtered)
    
    rawara_list = sorted([(k, v["qty"], v["cost"]) for k, v in rawara.items()], key=lambda x: x[2], reverse=True)
    pizza_list = sorted([(k, v["qty"], v["cost"]) for k, v in pizza.items()], key=lambda x: x[2], reverse=True)
    
    total_rawara = sum(v["cost"] for v in rawara.values())
    total_pizza = sum(v["cost"] for v in pizza.values())
    total = total_rawara + total_pizza
    
    return render_template_string('''
        <!DOCTYPE html>
        <html lang="sv">
        <head>
            <meta charset="UTF-8">
            <title>Svinnrapport – Varma Pizza Hub</title>
            <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
            <style>
                .period-buttons { margin: 16px 0; }
                .period-buttons a { 
                    display: inline-block; padding: 8px 16px; margin-right: 8px;
                    background: #3a3a3a; color: #f0f0f0; text-decoration: none; border-radius: 4px;
                }
                .period-buttons a.active { background: #217A4A; }
                .period-buttons a:hover { background: #4a4a4a; }
                .export-buttons { margin: 20px 0; }
                .export-buttons a {
                    display: inline-block; padding: 10px 20px; margin-right: 10px;
                    background: #217A4A; color: white; text-decoration: none; border-radius: 4px;
                }
                .export-buttons a:hover { background: #1a6039; }
                .summary-box { background: #2c2c2c; padding: 16px; border-radius: 8px; margin: 16px 0; }
                .summary-box h3 { color: #f4a261; margin-top: 0; }
                .summary-total { font-size: 1.5em; color: #ff6b6b; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>Svinnrapport</h1>
                
                <div class="period-buttons">
                    <a href="?period=7" class="{{ 'active' if period == '7' else '' }}">Senaste 7 dagar</a>
                    <a href="?period=30" class="{{ 'active' if period == '30' else '' }}">Senaste 30 dagar</a>
                    <a href="?period=90" class="{{ 'active' if period == '90' else '' }}">Senaste 90 dagar</a>
                </div>
                
                <div class="summary-box">
                    <h3>Sammanfattning ({{ days }} dagar)</h3>
                    <p>Råvarusvinn: <strong>{{ "%.2f"|format(total_rawara) }} kr</strong></p>
                    <p>Pizzasvinn: <strong>{{ "%.2f"|format(total_pizza) }} kr</strong></p>
                    <p class="summary-total">Totalt: {{ "%.2f"|format(total) }} kr</p>
                </div>
                
                <h2>Råvarusvinn</h2>
                <table>
                    <tr><th>Råvara</th><th>Mängd</th><th>Kostnad (kr)</th></tr>
                    {% for item, qty, cost in rawara_list %}
                    <tr>
                        <td>{{ item }}</td>
                        <td>{{ "%.3f"|format(qty) }}</td>
                        <td style="text-align:right">{{ "%.2f"|format(cost) }}</td>
                    </tr>
                    {% endfor %}
                    {% if not rawara_list %}
                    <tr><td colspan="3" style="text-align:center">Inget råvarusvinn under perioden</td></tr>
                    {% endif %}
                </table>
                
                <h2>Pizzasvinn</h2>
                <table>
                    <tr><th>Pizza</th><th>Antal</th><th>Kostnad (kr)</th></tr>
                    {% for item, qty, cost in pizza_list %}
                    <tr>
                        <td>{{ item }}</td>
                        <td>{{ qty|int }} st</td>
                        <td style="text-align:right">{{ "%.2f"|format(cost) }}</td>
                    </tr>
                    {% endfor %}
                    {% if not pizza_list %}
                    <tr><td colspan="3" style="text-align:center">Inget pizzasvinn under perioden</td></tr>
                    {% endif %}
                </table>
                
                <div class="export-buttons">
                    <a href="/svinn/rapport/pdf?period={{ period }}">Ladda ner PDF</a>
                    <a href="/svinn/rapport/csv?period={{ period }}">Ladda ner CSV</a>
                </div>
                
                <p><a href="/svinn">Tillbaka till svinn</a></p>
                <p><a href="/">Tillbaka till dashboard</a></p>
            </div>
        </body>
        </html>
    ''', period=period, days=days, rawara_list=rawara_list, pizza_list=pizza_list,
        total_rawara=total_rawara, total_pizza=total_pizza, total=total)

@app.route("/svinn/rapport/csv")
def svinn_rapport_csv():
    rows = _read_all_svinn()
    period = request.args.get("period", "30")
    try:
        days = int(period)
    except:
        days = 30
    
    filtered = _filter_svinn_by_days(rows, days)
    rawara, pizza = _aggregate_svinn(filtered)
    
    import io
    output = io.StringIO()
    writer = csv.writer(output)
    
    writer.writerow(["Svinnrapport", f"Senaste {days} dagar"])
    writer.writerow([])
    writer.writerow(["RÅVARUSVINN"])
    writer.writerow(["Råvara", "Mängd", "Kostnad (kr)"])
    for item, data in sorted(rawara.items(), key=lambda x: x[1]["cost"], reverse=True):
        writer.writerow([item, f"{data['qty']:.3f}", f"{data['cost']:.2f}"])
    
    writer.writerow([])
    writer.writerow(["PIZZASVINN"])
    writer.writerow(["Pizza", "Antal", "Kostnad (kr)"])
    for item, data in sorted(pizza.items(), key=lambda x: x[1]["cost"], reverse=True):
        writer.writerow([item, int(data["qty"]), f"{data['cost']:.2f}"])
    
    writer.writerow([])
    total = sum(v["cost"] for v in rawara.values()) + sum(v["cost"] for v in pizza.values())
    writer.writerow(["TOTALT", "", f"{total:.2f}"])
    
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=svinnrapport_{days}d.csv"}
    )

@app.route("/svinn/rapport/pdf")
def svinn_rapport_pdf():
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    import io
    
    rows = _read_all_svinn()
    period = request.args.get("period", "30")
    try:
        days = int(period)
    except:
        days = 30
    
    filtered = _filter_svinn_by_days(rows, days)
    rawara, pizza = _aggregate_svinn(filtered)
    
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    elements = []
    styles = getSampleStyleSheet()
    
    elements.append(Paragraph(f"Svinnrapport - Senaste {days} dagar", styles['Heading1']))
    elements.append(Spacer(1, 12))
    
    total_rawara = sum(v["cost"] for v in rawara.values())
    total_pizza = sum(v["cost"] for v in pizza.values())
    total = total_rawara + total_pizza
    
    elements.append(Paragraph(f"Råvarusvinn: {total_rawara:.2f} kr", styles['Normal']))
    elements.append(Paragraph(f"Pizzasvinn: {total_pizza:.2f} kr", styles['Normal']))
    elements.append(Paragraph(f"<b>Totalt: {total:.2f} kr</b>", styles['Normal']))
    elements.append(Spacer(1, 20))
    
    elements.append(Paragraph("Råvarusvinn", styles['Heading2']))
    if rawara:
        data = [["Råvara", "Mängd", "Kostnad"]]
        for item, d in sorted(rawara.items(), key=lambda x: x[1]["cost"], reverse=True):
            data.append([item, f"{d['qty']:.3f}", f"{d['cost']:.2f} kr"])
        t = Table(data, colWidths=[250, 100, 100])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#217A4A')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(t)
    else:
        elements.append(Paragraph("Inget råvarusvinn under perioden", styles['Normal']))
    
    elements.append(Spacer(1, 20))
    elements.append(Paragraph("Pizzasvinn", styles['Heading2']))
    if pizza:
        data = [["Pizza", "Antal", "Kostnad"]]
        for item, d in sorted(pizza.items(), key=lambda x: x[1]["cost"], reverse=True):
            data.append([item, f"{int(d['qty'])} st", f"{d['cost']:.2f} kr"])
        t = Table(data, colWidths=[250, 100, 100])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#217A4A')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(t)
    else:
        elements.append(Paragraph("Inget pizzasvinn under perioden", styles['Normal']))
    
    doc.build(elements)
    buffer.seek(0)
    
    return Response(
        buffer.getvalue(),
        mimetype="application/pdf",
        headers={"Content-Disposition": f"inline; filename=svinnrapport_{days}d.pdf"}
    )

@app.route("/kostnader/pdf")
def kostnader_pdf():
    pdf = build_costs_pdf_bytes()
    return Response(
        pdf,
        mimetype="application/pdf",
        headers={"Content-Disposition": "inline; filename=Varma_Pizza_Kostnadsoversikt.pdf"},
    )

PRODUKTION_LOG_PATH = os.path.join(os.path.dirname(__file__), 'data', 'produktion_logg.jsonl')
INVENTERING_CONFIG_PATH = os.path.join(os.path.dirname(__file__), 'inventering_config.json')
INVENTERING_LOG_PATH = os.path.join(os.path.dirname(__file__), 'data', 'inventering_logg.jsonl')

def load_inventering_config():
    try:
        with open(INVENTERING_CONFIG_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return {"locked": False, "locked_by": None, "locked_at": None, "authorized_users": {"michael": "varma2024", "daniel": "varma2024"}}

def save_inventering_config(config):
    with open(INVENTERING_CONFIG_PATH, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=4, ensure_ascii=False)

def is_inventering_locked():
    config = load_inventering_config()
    return config.get('locked', False)

def append_inventering_log(entry):
    os.makedirs(os.path.dirname(INVENTERING_LOG_PATH), exist_ok=True)
    with open(INVENTERING_LOG_PATH, 'a', encoding='utf-8') as f:
        f.write(json.dumps(entry, ensure_ascii=False) + '\n')

def read_inventering_logs():
    rows = []
    if not os.path.exists(INVENTERING_LOG_PATH):
        return rows
    with open(INVENTERING_LOG_PATH, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except:
                    pass
    return rows

def _append_produktion_log(entry):
    os.makedirs(os.path.dirname(PRODUKTION_LOG_PATH), exist_ok=True)
    with open(PRODUKTION_LOG_PATH, 'a', encoding='utf-8') as f:
        f.write(json.dumps(entry, ensure_ascii=False) + '\n')

def _read_produktion_logs():
    rows = []
    if not os.path.exists(PRODUKTION_LOG_PATH):
        return rows
    with open(PRODUKTION_LOG_PATH, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except:
                    pass
    return rows

def _update_lager_add_pizza(pizza_name, antal):
    lager = load_lager()
    fardiga = lager.get('fardiga_pizzor', {})
    current = fardiga.get(pizza_name, 0)
    if isinstance(current, dict):
        current = current.get('antal', 0)
    fardiga[pizza_name] = current + antal
    lager['fardiga_pizzor'] = fardiga
    with open('lager.json', 'w', encoding='utf-8') as f:
        json.dump(lager, f, indent=4, ensure_ascii=False)

@app.route('/produktion', methods=['GET', 'POST'])
def produktion():
    msg = ""
    error = ""
    pizza_names = get_all_pizza_names()
    
    if request.method == 'POST':
        pizza = request.form.get('pizza', '').strip()
        antal_str = request.form.get('antal', '0')
        signatur = request.form.get('signatur', '').strip()
        kommentar = request.form.get('kommentar', '').strip()
        
        try:
            antal = int(antal_str)
        except:
            antal = 0
        
        pass_id = request.form.get('pass_id', 'Arbetspass').strip()
        
        if not pizza:
            error = "Välj en pizza"
        elif antal <= 0:
            error = "Antal måste vara minst 1"
        elif not signatur:
            error = "Signatur är obligatorisk"
        else:
            _update_lager_add_pizza(pizza, antal)
            entry = {
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "date": datetime.now().strftime("%Y-%m-%d"),
                "pizza_name": pizza,
                "antal": antal,
                "signatur": signatur,
                "kommentar": kommentar,
                "pass_id": pass_id
            }
            _append_produktion_log(entry)
            msg = f"Lagt till {antal} st {pizza} i lager. Signerat av {signatur}."
    
    return render_template_string('''
        <!doctype html>
        <html lang="sv">
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <title>Produktion → Lager – PizzaHub</title>
            <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
            <script src="{{ url_for('static', filename='i18n.js') }}"></script>
            <style>
                body{font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif;margin:0;background:#f6f8f7;color:#111}
                header{background:#217A4A;color:#fff;padding:16px 18px}
                h1{margin:0;font-size:20px}
                .wrap{max-width:600px;margin:0 auto;padding:16px}
                .card{background:#fff;border:1px solid #e6ece8;border-radius:12px;padding:16px;margin:12px 0}
                label{font-weight:600;display:block;margin-bottom:6px}
                input,select,textarea{font-size:18px;width:100%;padding:14px;border:1px solid #cfd8d3;border-radius:10px;box-sizing:border-box;margin-bottom:12px}
                .btn{background:#217A4A;border:none;color:#fff;padding:16px;border-radius:12px;font-weight:700;width:100%;font-size:18px;cursor:pointer}
                .btn:active{transform:scale(0.99)}
                .btn-secondary{background:#eef6f1;color:#217A4A;border:2px solid #217A4A}
                .flash{border-radius:10px;padding:12px;margin:12px 0}
                .flash.success{background:#e9f7ef;border:1px solid #bfe6cd;color:#0f5d33}
                .flash.error{background:#fff0f0;border:1px solid #f3b3b3;color:#c00}
                a{color:#217A4A;text-decoration:none;font-weight:600}
            </style>
        </head>
        <body>
            <header>
                <h1>🍕 <span data-i18n="production.title">Registrera produktion → Lager</span></h1>
            </header>
            <div class="wrap">
                {% if error %}<div class="flash error">{{ error }}</div>{% endif %}
                {% if msg %}<div class="flash success">{{ msg }}</div>{% endif %}
                
                <form method="post">
                    <div class="card">
                        <label data-i18n="production.pizza">Pizza</label>
                        <select name="pizza" required>
                            {% for p in pizza_names %}
                            <option value="{{ p }}">{{ p }}</option>
                            {% endfor %}
                        </select>
                        
                        <label data-i18n="production.quantity">Antal</label>
                        <input type="number" name="antal" min="1" value="1" required>
                        
                        <label data-i18n="production.signature">Signatur (ditt namn)</label>
                        <input type="text" name="signatur" data-i18n-placeholder="production.signature_placeholder" placeholder="Skriv ditt namn" required>
                        
                        <label data-i18n="production.comment">Kommentar (valfri)</label>
                        <input type="text" name="kommentar" data-i18n-placeholder="production.comment_placeholder" placeholder="t.ex. extra batch">
                        
                        <label>Pass</label>
                        <select name="pass_id">
                            <option value="Arbetspass" selected>Arbetspass (standard)</option>
                            <option value="Morgon">Morgon</option>
                            <option value="Förmiddag">Förmiddag</option>
                            <option value="Eftermiddag">Eftermiddag</option>
                            <option value="Kväll">Kväll</option>
                            <option value="Extra">Extra</option>
                        </select>
                    </div>
                    
                    <div class="card">
                        <button class="btn" type="submit" data-i18n="production.add_to_inventory">✓ Lägg till i lager</button>
                    </div>
                </form>
                
                {% if msg %}
                <div class="card">
                    <a href="/produktion"><button class="btn btn-secondary" type="button" data-i18n="production.register_more">+ Registrera fler</button></a>
                </div>
                {% endif %}
                
                <div class="card">
                    <a href="/egenkontroll" data-i18n="production.back_kitchen">← Tillbaka till Kök/iPad</a> · <a href="/">Dashboard</a>
                </div>
            </div>
        </body>
        </html>
    ''', pizza_names=pizza_names, msg=msg, error=error)

@app.route('/ledning/produktion')
def ledning_produktion():
    if session.get('role') != 'admin':
        session['role'] = 'admin'
    
    logs = _read_produktion_logs()
    logs = logs[::-1]
    
    by_date = defaultdict(list)
    for r in logs:
        d = r.get('date', '')
        by_date[d].append(r)
    
    dates = sorted(by_date.keys(), reverse=True)
    summary = []
    for d in dates:
        rows = by_date[d]
        total = sum(r.get('antal', 0) for r in rows)
        summary.append({'date': d, 'rows': rows, 'total': total})
    
    return render_template_string('''
        <!doctype html>
        <html lang="sv">
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <title>Produktionslogg – Ledning</title>
            <style>
                body{font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif;margin:0;background:#f6f8f7;color:#111}
                header{background:#217A4A;color:#fff;padding:16px 18px}
                h1{margin:0;font-size:20px}
                .wrap{max-width:1100px;margin:0 auto;padding:16px}
                .card{background:#fff;border:1px solid #e6ece8;border-radius:12px;padding:14px;margin:12px 0}
                table{width:100%;border-collapse:collapse}
                th,td{border-bottom:1px solid #eef2ef;padding:10px;text-align:left}
                .muted{color:#4b5563}
                a{color:#217A4A;font-weight:700;text-decoration:none}
                .total{font-weight:700;color:#217A4A}
            </style>
        </head>
        <body>
            <header>
                <h1>📊 Produktionslogg</h1>
            </header>
            <div class="wrap">
                <div class="card">
                    <a href="/">← Dashboard</a> · <a href="/ledning">Ledning</a>
                </div>
                
                {% if not summary %}
                <div class="card"><div class="muted">Ingen produktion loggad ännu.</div></div>
                {% endif %}
                
                {% for day in summary %}
                <div class="card">
                    <div style="display:flex;justify-content:space-between;margin-bottom:10px">
                        <strong>{{ day.date }}</strong>
                        <span class="total">Totalt: {{ day.total }} st</span>
                    </div>
                    <table>
                        <thead>
                            <tr><th>Tid</th><th>Pizza</th><th>Antal</th><th>Signatur</th><th>Kommentar</th></tr>
                        </thead>
                        <tbody>
                            {% for r in day.rows %}
                            <tr>
                                <td class="muted">{{ r.timestamp }}</td>
                                <td>{{ r.pizza_name }}</td>
                                <td>{{ r.antal }} st</td>
                                <td>{{ r.signatur }}</td>
                                <td class="muted">{{ r.kommentar }}</td>
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
                {% endfor %}
            </div>
        </body>
        </html>
    ''', summary=summary)

@app.route('/inventering/login', methods=['GET', 'POST'])
def inventering_login():
    error = ""
    if request.method == 'POST':
        username = request.form.get('username', '').strip().lower()
        password = request.form.get('password', '').strip()
        config = load_inventering_config()
        authorized = config.get('authorized_users', {})
        if username in authorized and authorized[username] == password:
            session['inventering_user'] = username
            return redirect(url_for('inventering'))
        else:
            error = "Fel användarnamn eller lösenord"
    return render_template_string('''
        <!doctype html>
        <html lang="sv">
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <title>Inventering – Inloggning</title>
            <style>
                body{font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif;margin:0;background:#f6f8f7;color:#111}
                header{background:#217A4A;color:#fff;padding:16px 18px}
                h1{margin:0;font-size:20px}
                .wrap{max-width:400px;margin:40px auto;padding:16px}
                .card{background:#fff;border:1px solid #e6ece8;border-radius:12px;padding:20px;margin:12px 0}
                label{font-weight:600;display:block;margin-bottom:6px}
                input{font-size:18px;width:100%;padding:14px;border:1px solid #cfd8d3;border-radius:10px;box-sizing:border-box;margin-bottom:12px}
                .btn{background:#217A4A;border:none;color:#fff;padding:16px;border-radius:12px;font-weight:700;width:100%;font-size:18px;cursor:pointer}
                .error{background:#fff0f0;border:1px solid #f3b3b3;color:#c00;padding:12px;border-radius:10px;margin-bottom:12px}
                a{color:#217A4A;text-decoration:none;font-weight:600}
            </style>
        </head>
        <body>
            <header><h1>🔐 Inventering – Inloggning</h1></header>
            <div class="wrap">
                <div class="card">
                    <p style="color:#4b5563;margin-bottom:16px">Endast behöriga (Michael & Daniel) kan ändra ingående saldo.</p>
                    {% if error %}<div class="error">{{ error }}</div>{% endif %}
                    <form method="post">
                        <label>Användarnamn</label>
                        <input type="text" name="username" placeholder="michael eller daniel" required autofocus>
                        <label>Lösenord</label>
                        <input type="password" name="password" required>
                        <button class="btn" type="submit">Logga in</button>
                    </form>
                </div>
                <div class="card"><a href="/">← Tillbaka till Dashboard</a></div>
            </div>
        </body>
        </html>
    ''', error=error)

@app.route('/inventering/logout')
def inventering_logout():
    session.pop('inventering_user', None)
    return redirect(url_for('index'))

@app.route('/inventering')
def inventering():
    if 'inventering_user' not in session:
        return redirect(url_for('inventering_login'))
    
    config = load_inventering_config()
    locked = config.get('locked', False)
    locked_by = config.get('locked_by')
    locked_at = config.get('locked_at')
    user = session.get('inventering_user', '').capitalize()
    lager = load_lager()
    fardiga = lager.get('fardiga_pizzor', {})
    sekunda = lager.get('sekunda_pizzor', {})
    ingredienser = lager.get('ingredienser', {})
    logs = read_inventering_logs()[::-1][:20]
    
    return render_template_string('''
        <!doctype html>
        <html lang="sv">
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <title>Inventeringsläge – PizzaHub</title>
            <style>
                body{font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif;margin:0;background:#f6f8f7;color:#111}
                header{background:#217A4A;color:#fff;padding:16px 18px;display:flex;justify-content:space-between;align-items:center}
                h1{margin:0;font-size:20px}
                .wrap{max-width:900px;margin:0 auto;padding:16px}
                .card{background:#fff;border:1px solid #e6ece8;border-radius:12px;padding:16px;margin:12px 0}
                .locked-banner{background:#c0392b;color:#fff;padding:16px;border-radius:12px;margin:12px 0;text-align:center}
                .unlocked-banner{background:#27ae60;color:#fff;padding:16px;border-radius:12px;margin:12px 0;text-align:center}
                .btn{display:inline-block;padding:14px 20px;border-radius:12px;font-weight:700;text-decoration:none;border:none;cursor:pointer;font-size:16px}
                .btn-primary{background:#217A4A;color:#fff}
                .btn-danger{background:#c0392b;color:#fff}
                .btn-secondary{background:#eef6f1;color:#217A4A;border:2px solid #217A4A}
                .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:16px}
                table{width:100%;border-collapse:collapse}
                th,td{border-bottom:1px solid #eef2ef;padding:10px;text-align:left}
                .muted{color:#4b5563}
                a{color:#217A4A;text-decoration:none;font-weight:600}
                .user-badge{background:#fff3;padding:6px 12px;border-radius:8px;font-size:14px}
            </style>
        </head>
        <body>
            <header>
                <h1>📦 Inventeringsläge</h1>
                <div>
                    <span class="user-badge">Inloggad: {{ user }}</span>
                    <a href="/inventering/logout" style="color:#fff;margin-left:12px">Logga ut</a>
                </div>
            </header>
            <div class="wrap">
                {% if locked %}
                <div class="locked-banner">
                    🔒 <strong>LÅST</strong> – Drift har startat. Manuella ändringar är inte längre tillåtna.<br>
                    <small>Låst av {{ locked_by }} den {{ locked_at }}</small>
                </div>
                {% else %}
                <div class="unlocked-banner">
                    🔓 <strong>UPPLÅST</strong> – Du kan sätta ingående saldo, nollställa och justera lager.
                </div>
                {% endif %}
                
                <div class="card">
                    <a href="/">← Dashboard</a>
                </div>
                
                {% if not locked %}
                <div class="card">
                    <h3 style="margin-top:0">Åtgärder</h3>
                    <div style="display:flex;gap:12px;flex-wrap:wrap">
                        <a href="/inventering/saldo" class="btn btn-primary">📝 Sätt saldo</a>
                        <a href="/inventering/nollstall" class="btn btn-secondary">🗑️ Nollställ lager</a>
                        <a href="/inventering/las" class="btn btn-danger">🔒 Lås permanent</a>
                    </div>
                </div>
                {% endif %}
                
                <div class="card">
                    <h3 style="margin-top:0">Aktuellt lager – Färdiga pizzor</h3>
                    <table>
                        <tr><th>Pizza</th><th>Antal</th></tr>
                        {% for name, antal in fardiga.items() %}
                        <tr><td>{{ name }}</td><td>{{ antal }} st</td></tr>
                        {% endfor %}
                    </table>
                </div>
                
                <div class="card">
                    <h3 style="margin-top:0">Aktuellt lager – Sekunda</h3>
                    <table>
                        <tr><th>Pizza</th><th>Antal</th></tr>
                        {% for name, antal in sekunda.items() %}
                        <tr><td>{{ name }}</td><td>{{ antal }} st</td></tr>
                        {% endfor %}
                    </table>
                </div>
                
                {% if logs %}
                <div class="card">
                    <h3 style="margin-top:0">Senaste inventeringsändringar</h3>
                    <table>
                        <tr><th>Tid</th><th>Åtgärd</th><th>Användare</th></tr>
                        {% for log in logs %}
                        <tr>
                            <td class="muted">{{ log.timestamp }}</td>
                            <td>{{ log.action }}</td>
                            <td>{{ log.user }}</td>
                        </tr>
                        {% endfor %}
                    </table>
                </div>
                {% endif %}
            </div>
        </body>
        </html>
    ''', locked=locked, locked_by=locked_by, locked_at=locked_at, user=user, fardiga=fardiga, sekunda=sekunda, ingredienser=ingredienser, logs=logs)

@app.route('/inventering/saldo', methods=['GET', 'POST'])
def inventering_saldo():
    if 'inventering_user' not in session:
        return redirect(url_for('inventering_login'))
    if is_inventering_locked():
        return redirect(url_for('inventering'))
    
    user = session.get('inventering_user', '').capitalize()
    lager = load_lager()
    fardiga = lager.get('fardiga_pizzor', {})
    sekunda = lager.get('sekunda_pizzor', {})
    msg = ""
    
    if request.method == 'POST':
        typ = request.form.get('typ', 'fardiga')
        pizza = request.form.get('pizza', '').strip()
        antal = int(request.form.get('antal', 0))
        
        if typ == 'fardiga':
            lager['fardiga_pizzor'][pizza] = antal
        else:
            if 'sekunda_pizzor' not in lager:
                lager['sekunda_pizzor'] = {}
            lager['sekunda_pizzor'][pizza] = antal
        
        with open('lager.json', 'w', encoding='utf-8') as f:
            json.dump(lager, f, indent=4, ensure_ascii=False)
        
        append_inventering_log({
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "action": f"Satt saldo: {pizza} ({typ}) = {antal} st",
            "user": user,
            "type": "set_saldo"
        })
        msg = f"Saldo uppdaterat: {pizza} = {antal} st"
        lager = load_lager()
        fardiga = lager.get('fardiga_pizzor', {})
        sekunda = lager.get('sekunda_pizzor', {})
    
    pizza_names = list(fardiga.keys()) + [p for p in sekunda.keys() if p not in fardiga]
    
    return render_template_string('''
        <!doctype html>
        <html lang="sv">
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <title>Sätt saldo – Inventering</title>
            <style>
                body{font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif;margin:0;background:#f6f8f7;color:#111}
                header{background:#217A4A;color:#fff;padding:16px 18px}
                h1{margin:0;font-size:20px}
                .wrap{max-width:600px;margin:0 auto;padding:16px}
                .card{background:#fff;border:1px solid #e6ece8;border-radius:12px;padding:16px;margin:12px 0}
                label{font-weight:600;display:block;margin-bottom:6px}
                input,select{font-size:18px;width:100%;padding:14px;border:1px solid #cfd8d3;border-radius:10px;box-sizing:border-box;margin-bottom:12px}
                .btn{background:#217A4A;border:none;color:#fff;padding:16px;border-radius:12px;font-weight:700;width:100%;font-size:18px;cursor:pointer}
                .success{background:#e9f7ef;border:1px solid #bfe6cd;color:#0f5d33;padding:12px;border-radius:10px;margin-bottom:12px}
                a{color:#217A4A;text-decoration:none;font-weight:600}
                table{width:100%;border-collapse:collapse}
                th,td{border-bottom:1px solid #eef2ef;padding:8px;text-align:left}
            </style>
        </head>
        <body>
            <header><h1>📝 Sätt ingående saldo</h1></header>
            <div class="wrap">
                {% if msg %}<div class="success">{{ msg }}</div>{% endif %}
                <div class="card">
                    <form method="post">
                        <label>Typ</label>
                        <select name="typ">
                            <option value="fardiga">Färdiga pizzor</option>
                            <option value="sekunda">Sekunda pizzor</option>
                        </select>
                        <label>Pizza</label>
                        <select name="pizza">
                            {% for p in pizza_names %}<option value="{{ p }}">{{ p }}</option>{% endfor %}
                        </select>
                        <label>Nytt saldo</label>
                        <input type="number" name="antal" min="0" value="0" required>
                        <button class="btn" type="submit">Spara saldo</button>
                    </form>
                </div>
                <div class="card">
                    <h4 style="margin-top:0">Aktuella saldon</h4>
                    <strong>Färdiga:</strong>
                    <table>{% for name, antal in fardiga.items() %}<tr><td>{{ name }}</td><td>{{ antal }} st</td></tr>{% endfor %}</table>
                    <strong style="margin-top:12px;display:block">Sekunda:</strong>
                    <table>{% for name, antal in sekunda.items() %}<tr><td>{{ name }}</td><td>{{ antal }} st</td></tr>{% endfor %}</table>
                </div>
                <div class="card"><a href="/inventering">← Tillbaka</a></div>
            </div>
        </body>
        </html>
    ''', msg=msg, fardiga=fardiga, sekunda=sekunda, pizza_names=pizza_names)

@app.route('/inventering/nollstall', methods=['GET', 'POST'])
def inventering_nollstall():
    if 'inventering_user' not in session:
        return redirect(url_for('inventering_login'))
    if is_inventering_locked():
        return redirect(url_for('inventering'))
    
    user = session.get('inventering_user', '').capitalize()
    msg = ""
    
    if request.method == 'POST':
        confirm = request.form.get('confirm', '')
        if confirm == 'NOLLSTÄLL':
            lager = load_lager()
            for pizza in lager.get('fardiga_pizzor', {}):
                lager['fardiga_pizzor'][pizza] = 0
            for pizza in lager.get('sekunda_pizzor', {}):
                lager['sekunda_pizzor'][pizza] = 0
            with open('lager.json', 'w', encoding='utf-8') as f:
                json.dump(lager, f, indent=4, ensure_ascii=False)
            append_inventering_log({
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "action": "Nollställde allt lager",
                "user": user,
                "type": "reset"
            })
            msg = "Allt lager har nollställts!"
    
    return render_template_string('''
        <!doctype html>
        <html lang="sv">
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <title>Nollställ lager – Inventering</title>
            <style>
                body{font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif;margin:0;background:#f6f8f7;color:#111}
                header{background:#c0392b;color:#fff;padding:16px 18px}
                h1{margin:0;font-size:20px}
                .wrap{max-width:500px;margin:0 auto;padding:16px}
                .card{background:#fff;border:1px solid #e6ece8;border-radius:12px;padding:16px;margin:12px 0}
                .warning{background:#fff3cd;border:2px solid #ffc107;padding:16px;border-radius:12px;margin:12px 0}
                label{font-weight:600;display:block;margin-bottom:6px}
                input{font-size:18px;width:100%;padding:14px;border:1px solid #cfd8d3;border-radius:10px;box-sizing:border-box;margin-bottom:12px}
                .btn-danger{background:#c0392b;border:none;color:#fff;padding:16px;border-radius:12px;font-weight:700;width:100%;font-size:18px;cursor:pointer}
                .success{background:#e9f7ef;border:1px solid #bfe6cd;color:#0f5d33;padding:12px;border-radius:10px;margin-bottom:12px}
                a{color:#217A4A;text-decoration:none;font-weight:600}
            </style>
        </head>
        <body>
            <header><h1>🗑️ Nollställ lager</h1></header>
            <div class="wrap">
                {% if msg %}<div class="success">{{ msg }}</div>{% endif %}
                <div class="warning">
                    <strong>⚠️ Varning!</strong><br>
                    Detta nollställer alla pizzor (färdiga och sekunda) till 0.<br>
                    Åtgärden kan inte ångras.
                </div>
                <div class="card">
                    <form method="post">
                        <label>Skriv NOLLSTÄLL för att bekräfta</label>
                        <input type="text" name="confirm" placeholder="NOLLSTÄLL" required>
                        <button class="btn-danger" type="submit">Nollställ allt lager</button>
                    </form>
                </div>
                <div class="card"><a href="/inventering">← Avbryt</a></div>
            </div>
        </body>
        </html>
    ''', msg=msg)

@app.route('/inventering/las', methods=['GET', 'POST'])
def inventering_las():
    if 'inventering_user' not in session:
        return redirect(url_for('inventering_login'))
    if is_inventering_locked():
        return redirect(url_for('inventering'))
    
    user = session.get('inventering_user', '').capitalize()
    
    if request.method == 'POST':
        confirm = request.form.get('confirm', '')
        if confirm == 'LÅS':
            config = load_inventering_config()
            config['locked'] = True
            config['locked_by'] = user
            config['locked_at'] = datetime.now().strftime("%Y-%m-%d %H:%M")
            save_inventering_config(config)
            append_inventering_log({
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "action": "Låste inventeringsläget permanent – drift startar",
                "user": user,
                "type": "lock"
            })
            return redirect(url_for('inventering'))
    
    return render_template_string('''
        <!doctype html>
        <html lang="sv">
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <title>Lås inventering – PizzaHub</title>
            <style>
                body{font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif;margin:0;background:#f6f8f7;color:#111}
                header{background:#c0392b;color:#fff;padding:16px 18px}
                h1{margin:0;font-size:20px}
                .wrap{max-width:500px;margin:0 auto;padding:16px}
                .card{background:#fff;border:1px solid #e6ece8;border-radius:12px;padding:16px;margin:12px 0}
                .warning{background:#fff3cd;border:2px solid #ffc107;padding:16px;border-radius:12px;margin:12px 0}
                label{font-weight:600;display:block;margin-bottom:6px}
                input{font-size:18px;width:100%;padding:14px;border:1px solid #cfd8d3;border-radius:10px;box-sizing:border-box;margin-bottom:12px}
                .btn-danger{background:#c0392b;border:none;color:#fff;padding:16px;border-radius:12px;font-weight:700;width:100%;font-size:18px;cursor:pointer}
                a{color:#217A4A;text-decoration:none;font-weight:600}
            </style>
        </head>
        <body>
            <header><h1>🔒 Lås permanent</h1></header>
            <div class="wrap">
                <div class="warning">
                    <strong>⚠️ PERMANENT LÅSNING</strong><br><br>
                    När du låser startar drift-läge:<br>
                    • Ingen kan längre ändra saldo manuellt<br>
                    • Lager kan endast ändras via produktion och svinn<br>
                    • Låsningen kan INTE ångras<br><br>
                    <strong>Gör detta endast när inventering är klar och drift ska starta!</strong>
                </div>
                <div class="card">
                    <form method="post">
                        <label>Skriv LÅS för att bekräfta</label>
                        <input type="text" name="confirm" placeholder="LÅS" required>
                        <button class="btn-danger" type="submit">🔒 Lås permanent</button>
                    </form>
                </div>
                <div class="card"><a href="/inventering">← Avbryt</a></div>
            </div>
        </body>
        </html>
    ''')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)