import cv2
import mediapipe as mp

##Invocar las herramientas de mediapipe

mp_drawing = mp.solutions.drawing_utils
mp_hands = mp.solutions.hands


#detector de manos

hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=2,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7
)

captura = cv2.VideoCapture(0)

if not captura.isOpened():
    print("No se abrio")

while(True):
    #ret booleano(T: si el frame se lee, F: Caso contrario)
    #Imagen es la matrix
    ret, imagen = captura.read()

    img_rgb = cv2.cvtColor(imagen, cv2.COLOR_BGR2RGB)

    #Procesar la imagen RGB para detectar las manitas
    resultados = hands.process(img_rgb)

    #Si hay manos en la foto, entonces dibujar las esquinas y las lineas
    if resultados.multi_hand_landmarks:
        for mano_landmarks in resultados.multi_hand_landmarks:
            mp_drawing.draw_landmarks(
                imagen,
                mano_landmarks,
                mp_hands.HAND_CONNECTIONS,
                mp_drawing.DrawingSpec(color=(0,255,0), thickness=3, circle_radius=3),
                mp_drawing.DrawingSpec(color=(0,0,255), thickness=3, circle_radius=3)
            )

    if ret == True:
        cv2.imshow('Video', imagen)
        if cv2.waitKey(1) & 0xFF == ord('s'): break
        #else:break
captura.release()
cv2.destroyAllWindows()