import cv2
import numpy as np
from matplotlib import pyplot as plt
import easyocr

imagen = cv2.imread('/home/tonyg/Escuela/7moCuatrimestre/FundamentosIA/Images/qr.jpg')
imageng = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY) #Gris

encontrar = False

qrDetector = cv2.QRCodeDetector()
retQr, decodeInfoQr, puntosQr, _ = qrDetector.detectAndDecodeMulti(imagen)

if retQr and puntosQr is not None:
    for info, pts in zip(decodeInfoQr, puntosQr):
        if info:
            encontrar = True
            print(f"Contenido: {info}")
            pts = pts.astype(int)
            ### dibujar bbx o roi
            cv2.polylines(imagen,[pts], True,(0,255,0), 2)

plt.figure(figsize=(12,6))
plt.subplot(231), plt.imshow(cv2.cvtColor(imagen, cv2.COLOR_BGR2RGB)), plt.title("QR")

plt.show()
