import os
import logging
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import ImageReader
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from datetime import date, datetime
from inventory import InventoryManager

logger = logging.getLogger(__name__)

def skapa_rapport_pdf(filnamn="data/rapporter/rapport.pdf", inventory_manager=None):
    """
    Skapa en detaljerad PDF-rapport över lagerhantering
    
    Args:
        filnamn (str): Sökväg till PDF-filen som ska skapas
        inventory_manager (InventoryManager): Instans av lagerhanteraren
    
    Returns:
        bool: True om rapporten skapades framgångsrikt, False annars
    """
    try:
        # Skapa katalog om den inte finns
        os.makedirs(os.path.dirname(filnamn), exist_ok=True)
        
        # Hämta lagerdata
        if inventory_manager is None:
            inventory_manager = InventoryManager()
        
        ingredients = inventory_manager.get_all_ingredients()
        low_stock_ingredients = inventory_manager.get_low_stock_ingredients()
        
        # Skapa PDF-dokument
        doc = SimpleDocTemplate(filnamn, pagesize=letter)
        story = []
        styles = getSampleStyleSheet()
        
        # Titel
        title = Paragraph("Varma Pizza Hub – Lagerrapport", styles['Title'])
        story.append(title)
        story.append(Spacer(1, 20))
        
        # Datum och tid
        date_time = Paragraph(f"Genererad: {datetime.now().strftime('%Y-%m-%d %H:%M')}", styles['Normal'])
        story.append(date_time)
        story.append(Spacer(1, 20))
        
        # Sammanfattning
        summary_title = Paragraph("Sammanfattning", styles['Heading2'])
        story.append(summary_title)
        story.append(Spacer(1, 12))
        
        total_ingredients = len(ingredients)
        low_stock_count = len(low_stock_ingredients)
        ok_stock_count = total_ingredients - low_stock_count
        
        summary_data = [
            ["Totalt antal ingredienser", str(total_ingredients)],
            ["Ingredienser med lågt lager", str(low_stock_count)],
            ["Ingredienser med OK lager", str(ok_stock_count)],
            ["Varningsnivå", f"{(low_stock_count/total_ingredients*100):.1f}%" if total_ingredients > 0 else "0%"]
        ]
        
        summary_table = Table(summary_data, colWidths=[300, 100])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(summary_table)
        story.append(Spacer(1, 30))
        
        # Ingredienser med lågt lager
        if low_stock_ingredients:
            low_stock_title = Paragraph("⚠️ Ingredienser med lågt lager", styles['Heading2'])
            story.append(low_stock_title)
            story.append(Spacer(1, 12))
            
            low_stock_data = [["Ingrediens", "Aktuellt lager", "Enhet", "Min. lager", "Status"]]
            for ingredient in low_stock_ingredients:
                deficit = ingredient['min_stock'] - ingredient['stock']
                status = f"Behöver {deficit} {ingredient['unit']}"
                low_stock_data.append([
                    ingredient['name'],
                    str(ingredient['stock']),
                    ingredient['unit'],
                    str(ingredient['min_stock']),
                    status
                ])
            
            low_stock_table = Table(low_stock_data, colWidths=[120, 80, 60, 80, 120])
            low_stock_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.red),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.mistyrose),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTSIZE', (0, 1), (-1, -1), 9),
            ]))
            
            story.append(low_stock_table)
            story.append(Spacer(1, 30))
        
        # Komplett lagerförteckning
        inventory_title = Paragraph("Komplett lagerförteckning", styles['Heading2'])
        story.append(inventory_title)
        story.append(Spacer(1, 12))
        
        inventory_data = [["Ingrediens", "Lager", "Enhet", "Min. lager", "Status", "Senast uppdaterad"]]
        for ingredient in sorted(ingredients, key=lambda x: x['name']):
            status = "⚠️ Lågt" if ingredient['stock'] <= ingredient.get('min_stock', 10) else "✅ OK"
            last_updated = ingredient.get('updated_at', '').split('T')[0] if ingredient.get('updated_at') else 'Okänd'
            inventory_data.append([
                ingredient['name'],
                str(ingredient['stock']),
                ingredient['unit'],
                str(ingredient.get('min_stock', 10)),
                status,
                last_updated
            ])
        
        inventory_table = Table(inventory_data, colWidths=[100, 60, 50, 60, 60, 80])
        inventory_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.green),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.lightgreen),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
        ]))
        
        story.append(inventory_table)
        story.append(Spacer(1, 30))
        
        # Rekommendationer
        recommendations_title = Paragraph("Rekommendationer", styles['Heading2'])
        story.append(recommendations_title)
        story.append(Spacer(1, 12))
        
        recommendations = []
        
        if low_stock_count > 0:
            recommendations.append(f"• {low_stock_count} ingredienser behöver omedelbar påfyllning")
        
        if low_stock_count > total_ingredients * 0.3:
            recommendations.append("• Hög andel ingredienser med lågt lager - överväg att justera beställningsrutiner")
        
        if not recommendations:
            recommendations.append("• Alla ingredienser har tillräckligt lager")
            recommendations.append("• Fortsätt med regelbunden övervakning")
        
        recommendations.append("• Uppdatera lagerantal regelbundet för noggrann rapportering")
        recommendations.append("• Använd e-postvarningar för att hålla koll på lågt lager")
        
        for rec in recommendations:
            rec_p = Paragraph(rec, styles['Normal'])
            story.append(rec_p)
            story.append(Spacer(1, 6))
        
        # Bygg PDF
        doc.build(story)
        
        logger.info(f"PDF-rapport skapad: {filnamn}")
        return True
        
    except Exception as e:
        logger.error(f"Fel vid skapande av PDF-rapport: {e}")
        return False

def skapa_enkel_rapport_pdf(filnamn="data/rapporter/enkel_rapport.pdf"):
    """
    Skapa en enkel PDF-rapport (original implementation)
    
    Args:
        filnamn (str): Sökväg till PDF-filen som ska skapas
    
    Returns:
        bool: True om rapporten skapades framgångsrikt, False annars
    """
    try:
        # Skapa katalog om den inte finns
        os.makedirs(os.path.dirname(filnamn), exist_ok=True)
        
        c = canvas.Canvas(filnamn)
        c.setFont("Helvetica-Bold", 14)
        c.drawString(100, 800, "Varma Pizza Hub – Veckorapport")
        c.setFont("Helvetica", 10)
        c.drawString(100, 780, f"Datum: {date.today().isoformat()}")

        # Exempeldata – ersätt med riktig data senare
        y = 750
        rader = [
            "Antal producerade pizzor: 420",
            "Totalt svinn (kg): 3.5",
            "Lagersaldo tomatsås: 12.0 liter",
            "Totala kostnader: 5 750 kr"
        ]
        for rad in rader:
            c.drawString(100, y, rad)
            y -= 20

        c.save()
        
        logger.info(f"Enkel PDF-rapport skapad: {filnamn}")
        return True
        
    except Exception as e:
        logger.error(f"Fel vid skapande av enkel PDF-rapport: {e}")
        return False