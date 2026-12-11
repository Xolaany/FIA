import sys
import cv2
import numpy as np
import easyocr

qrDetector = cv2.QRCodeDetector()

captura = cv2.VideoCapture(2)

if not captura.isOpened():
    print("No se abrio")
    sys.exit()  # noqa: F821



while(True):
    ret, imagen = captura.read()
    imageng = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY) #Gris

    encontrar = False

    retQr, decodeInfoQr, puntosQr, _ = qrDetector.detectAndDecodeMulti(imagen)


    if ret == True:

        if retQr and puntosQr is not None:
            for info, pts in zip(decodeInfoQr, puntosQr):
                if info:
                    encontrar = True
                    print(f"Contenido: {info}")
                    pts = pts.astype(int)
                    ### dibujar bbx o roi
                    cv2.polylines(imagen,[pts], True,(0,255,0), 2)


        cv2.imshow('QRLive', imagen)

        if cv2.waitKey(1) & 0xFF == ord('s'): break

        #else:break
captura.release()
cv2.destroyAllWindows()