import cv2
import mediapipe as mp

##Invocar las herramientas de mediapipe

mp_drawing = mp.solutions.drawing_utils
mp_face_mesh = mp.solutions.face_mesh
mp_drawing_styles = mp.solutions.drawing_styles

#detector de caritas

face_mesh = mp_face_mesh.FaceMesh(
    static_image_mode = False,
    max_num_faces = 1,
    refine_landmarks = True,
    min_detection_confidence = 0.7,
    min_tracking_confidence = 0.7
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
    resultados = face_mesh.process(img_rgb)

    #Si hay manos en la foto, entonces dibujar las esquinas y las lineas
    if resultados.multi_face_landmarks:
        for face_landmarks in resultados.multi_face_landmarks:
            mp_drawing.draw_landmarks(
                image = imagen,
                landmark_list =  face_landmarks,
                connections=mp_face_mesh.FACEMESH_TESSELATION,
                landmark_drawing_spec = None,
                connection_drawing_spec = mp_drawing_styles.get_default_face_mesh_tesselation_style()
            )

    if ret == True:
        cv2.imshow('Video', imagen)
        if cv2.waitKey(1) & 0xFF == ord('s'): break
        #else:break
captura.release()
cv2.destroyAllWindows()