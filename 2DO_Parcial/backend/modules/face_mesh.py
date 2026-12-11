import cv2
import asyncio
import mediapipe as mp
from fastapi import Request
from fastapi.responses import StreamingResponse

mp_drawing = mp.solutions.drawing_utils
mp_face_mesh = mp.solutions.face_mesh
mp_drawing_styles = mp.solutions.drawing_styles

async def video_mesh_gen(request: Request, camera_index: int = 0):
    captura = cv2.VideoCapture(camera_index)
    if not captura.isOpened():
        captura = cv2.VideoCapture(1)
    if not captura.isOpened():
        captura = cv2.VideoCapture(2)

    # Detector de caritas
    with mp_face_mesh.FaceMesh( static_image_mode=False, max_num_faces=1, refine_landmarks=True, min_detection_confidence=0.7, min_tracking_confidence=0.7
    ) as face_mesh:
        try:
            while captura.isOpened():
                if await request.is_disconnected():
                    break

                # ret: si el frame se lee, imagen: la matriz
                ret, imagen = captura.read()
                if not ret or imagen is None:
                    await asyncio.sleep(0.03)
                    continue

                # Imagen RGB para el detector de caritas
                img_rgb = cv2.cvtColor(imagen, cv2.COLOR_BGR2RGB)

                # Procesar la imagen RGB
                resultados = face_mesh.process(img_rgb)

                # Si hay rostros detectados, dibujar la teselación de la malla facial
                if resultados.multi_face_landmarks:
                    for face_landmarks in resultados.multi_face_landmarks:
                        mp_drawing.draw_landmarks(
                            image=imagen,
                            landmark_list=face_landmarks,
                            connections=mp_face_mesh.FACEMESH_TESSELATION,
                            landmark_drawing_spec=None,
                            connection_drawing_spec=mp_drawing_styles.get_default_face_mesh_tesselation_style()
                        )

                # Codificar a JPG para transmitir por HTTP al frontend de C#
                _, buffer = cv2.imencode('.jpg', imagen, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
                frame_bytes = buffer.tobytes()

                yield (
                    b'--frame\r\n'
                    b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n'
                )

                await asyncio.sleep(0.03)
        finally:
            captura.release()

def stream_video_mesh(request: Request):
    return StreamingResponse(
        video_mesh_gen(request),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )
