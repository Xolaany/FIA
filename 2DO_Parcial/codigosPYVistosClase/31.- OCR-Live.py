import sys
import cv2
import numpy as np
import easyocr

captura = cv2.VideoCapture(2)

idiomas = easyocr.Reader(['es', 'en'], gpu=True)

if not captura.isOpened():
    print("No se abrio")
    sys.exit()  # noqa: F821



while(True):
    ret, imagen = captura.read()
    imageng = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY) #Gris

    imgConv = cv2.GaussianBlur(imageng, (5,5), 0 )
    _, binary = cv2.threshold(imgConv, 130, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    kernel1 = np.ones((5,5), np.uint8)
    erosion = cv2.erode(binary, kernel1, iterations=2)
    dilate = cv2.dilate(binary, kernel1, iterations=5)


    textBin = idiomas.readtext(binary, detail=0, batch_size=4) #texto en la imagen binaria
    textEro = idiomas.readtext(erosion, detail=0, batch_size=4) #Texto en erosionada
    textDil = idiomas.readtext(dilate, detail=0, batch_size=4) #Texto en la dilatada

    if ret == True:

        cv2.imshow('Video Crudo', imageng)
        cv2.imshow('Binario', binary)
        cv2.imshow("Erode", erosion)
        #cv2.imshow('Adaptativo', binary2)
        #cv2.imshow('Otsu', binary3)
        #cv2.imshow('Inverso', binaryInv)
        print(
            f"\rBinaria: {textBin} | Erosion: {textEro} | Dilate: {textDil}                ",
            end="",
            flush=True,
        )

        if cv2.waitKey(1) & 0xFF == ord('s'): break

        #else:break
captura.release()
cv2.destroyAllWindows()