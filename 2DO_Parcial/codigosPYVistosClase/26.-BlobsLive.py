import sys
import cv2
import numpy as np

captura = cv2.VideoCapture(2)


if not captura.isOpened():
    print("No se abrio")
    sys.exit()  # noqa: F821



while(True):
    ret, imagen = captura.read()
    imagen = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY) #Gris

    imgConv = cv2.GaussianBlur(imagen, (17,17), 0)

    _, binary = cv2.threshold(imgConv, 190, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    #binary2 = cv2.adaptiveThreshold(imagen, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 55, 2)

    #_, binary3 = cv2.threshold(imagen, 127, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

#Inversa
    #binaryInv = cv2.bitwise_not(binary)
    kernel1 = np.ones((3,3), np.uint8)
    erosion = cv2.erode(binary, kernel1, iterations=12)

    blobsBin, _ = cv2.connectedComponents(binary)
    blobsEro, _ = cv2.connectedComponents(erosion)

    if ret == True:

        cv2.imshow('Video Crudo', imagen)
        cv2.imshow('Binario', binary)
        cv2.imshow("Erode", erosion)
        #cv2.imshow('Adaptativo', binary2)
        #cv2.imshow('Otsu', binary3)
        #cv2.imshow('Inverso', binaryInv)
        print(
        f"\rBinaria: {blobsBin - 1} | Erode: {blobsEro - 1} |",
            end="",
            flush=True,
        )

        if cv2.waitKey(1) & 0xFF == ord('s'): break

        #else:break
captura.release()
cv2.destroyAllWindows()