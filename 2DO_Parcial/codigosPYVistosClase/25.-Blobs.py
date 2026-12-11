import cv2
import numpy as np
from matplotlib import pyplot as plt
from matplotlib.pyplot import subplot

imagen = cv2.imread('/home/tonyg/Escuela/7moCuatrimestre/FundamentosIA/Images/1.jpg')
imageng = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY) #Gris

#Convolución <- Extrae las caracteristicas que nos importan

imgConv = cv2.GaussianBlur(imageng, (25,25), 0 )

#Binarizar las caracteristicas extraidas, dejando como 1 lo importante y 0 lo no relevante
_, binary = cv2.threshold(imgConv, 128, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

#Morfologia matematica
kernel1 = np.ones((3,3), np.uint8)
erosion = cv2.erode(binary, kernel1, iterations=95)

dilate = cv2.dilate(binary, kernel1, iterations=1)

#Machine Learning
#Algoritmos de aprendizaje supervisado
blobsBin, _ = cv2.connectedComponents(binary)
blobsEro, _ = cv2.connectedComponents(erosion)
blobsDilate, _ = cv2.connectedComponents(dilate)

print("Binaria", blobsBin - 1)
print("Erode", blobsEro - 1)
print("Dilate", blobsDilate - 1)


plt.figure(figsize=(12,6))
plt.subplot(231), plt.imshow(imagen, cmap="gray"), plt.title("Gris")
plt.subplot(232), plt.imshow(imgConv, cmap="gray"), plt.title("Conv")
plt.subplot(233), plt.imshow(binary, cmap="gray"), plt.title("Binaria")
plt.subplot(234), plt.imshow(erosion, cmap="gray"), plt.title("Erosion")
plt.subplot(235), plt.imshow(dilate, cmap="gray"), plt.title("Dilate")


plt.show()