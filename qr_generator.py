import qrcode
import os

def skapa_qr(text, filnamn):
    qr = qrcode.QRCode(version=1, box_size=10, border=4)
    qr.add_data(text)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    mapp = "static/qr/"
    os.makedirs(mapp, exist_ok=True)
    img.save(os.path.join(mapp, filnamn))