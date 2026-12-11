import cv2
import numpy as np
from matplotlib import pyplot as plt
import easyocr

imagen = cv2.imread('/home/tonyg/Escuela/7moCuatrimestre/FundamentosIA/Images/Naranjas.jfif')
imageng = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY) #Gris

imgConv = cv2.GaussianBlur(imageng, (25,25), 0 )
_, binary = cv2.threshold(imgConv, 128, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

kernel1 = np.ones((3,3), np.uint8)
erosion = cv2.erode(binary, kernel1, iterations=10)
dilate = cv2.dilate(binary, kernel1, iterations=5)

#Uso del OCR

idiomas = easyocr.Reader(['es', 'en'], gpu=True)

textBin = idiomas.readtext(binary) #texto en la imagen binaria
textEro = idiomas.readtext(erosion) #Texto en erosionada
textDil = idiomas.readtext(dilate) #Texto en la dilatada

print("Binaria", [x[1] for x in textBin])
print("Erosion", [x[1] for x in textEro])
print("Dilate", [x[1] for x in textDil])

plt.figure(figsize=(10,4))
