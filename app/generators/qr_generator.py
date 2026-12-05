from io import BytesIO

import qrcode

def qr_png(url):
    qr = qrcode.QRCode(box_size=8, border=4)
    qr.add_data(url)
    image = qr.make_image(fill_color="black", back_color="white")
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()
