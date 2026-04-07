import os
import smtplib
from email.message import EmailMessage
import logging

logger = logging.getLogger(__name__)

EMAIL_ADDRESS = os.environ.get("EMAIL_ADDRESS")
EMAIL_PASSWORD = os.environ.get("EMAIL_PASSWORD")

def skicka_epost(mottagare, ämne, innehåll, bifogad_fil=None):
    """
    Skicka e-post via Gmail SMTP
    
    Args:
        mottagare (str): E-postadress till mottagare
        ämne (str): E-postens ämne
        innehåll (str): E-postens innehåll
        bifogad_fil (str, optional): Sökväg till bifogad fil
    
    Returns:
        bool: True om e-post skickades framgångsrikt, False annars
    """
    if not EMAIL_ADDRESS or not EMAIL_PASSWORD:
        logger.error("E-postuppgifter saknas. Kontrollera EMAIL_ADDRESS och EMAIL_PASSWORD.")
        return False
    
    try:
        msg = EmailMessage()
        msg["From"] = EMAIL_ADDRESS
        msg["To"] = mottagare
        msg["Subject"] = ämne
        msg.set_content(innehåll)

        if bifogad_fil and os.path.exists(bifogad_fil):
            with open(bifogad_fil, "rb") as f:
                filnamn = os.path.basename(bifogad_fil)
                msg.add_attachment(f.read(), maintype="application", subtype="octet-stream", filename=filnamn)

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            smtp.send_message(msg)
        
        logger.info(f"E-post skickad framgångsrikt till {mottagare}")
        return True
        
    except Exception as e:
        logger.error(f"Fel vid skickande av e-post: {e}")
        return False

def skicka_lågt_lager_varning(mottagare, ingredienser_med_lågt_lager):
    """
    Skicka varning om lågt lager för ingredienser
    
    Args:
        mottagare (str): E-postadress till mottagare
        ingredienser_med_lågt_lager (list): Lista över ingredienser med lågt lager
    
    Returns:
        bool: True om e-post skickades framgångsrikt, False annars
    """
    if not ingredienser_med_lågt_lager:
        return True
    
    ämne = "⚠️ Varning: Lågt lager - Varma PizzaHub"
    
    innehåll = f"""Hej!

Detta är en automatisk varning från lagersystemet på Varma PizzaHub.

Följande ingredienser har lågt lager och behöver påfyllning:

"""
    
    for ingrediens in ingredienser_med_lågt_lager:
        innehåll += f"• {ingrediens['name']}: {ingrediens['stock']} {ingrediens['unit']} (Min: {ingrediens['min_stock']})\n"
    
    innehåll += f"""

Totalt {len(ingredienser_med_lågt_lager)} ingredienser behöver påfyllning.

Logga in på lagersystemet för att uppdatera lagerantal:
http://localhost:5000

Med vänliga hälsningar,
Varma PizzaHub Lagersystem
"""
    
    return skicka_epost(mottagare, ämne, innehåll)