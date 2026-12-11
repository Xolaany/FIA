import cv2
import numpy as np
from typing import Optional
from fastapi import APIRouter, Request, HTTPException, status, UploadFile, File, Form, Response
from pydantic import BaseModel
from bd import BaseDatos
from modules.face_mesh import stream_video_mesh
from modules.videoCapture import videoPost
import modules.vision_pipeline as vision

router = APIRouter(tags=["Auth, FaceMesh, VideoCapture & Processing"])

class UsuarioRegistro(BaseModel):
    nombre: str
    apellido_paterno: str
    apellido_materno: str
    correo: str
    usuario: str
    contrasena: str

class UsuarioLogin(BaseModel):
    usuario: str
    contrasena: str


def bytes_to_cv2(image_bytes: bytes):
    np_arr = np.frombuffer(image_bytes, np.uint8)
    return cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

def cv2_to_bytes(img, ext=".png") -> bytes:
    _, buf = cv2.imencode(ext, img)
    return buf.tobytes()


@router.post("/api/registro", status_code=status.HTTP_201_CREATED)
async def registrar_usuario(datos: UsuarioRegistro):
    if not all([datos.nombre.strip(), datos.apellido_paterno.strip(),
                datos.apellido_materno.strip(), datos.correo.strip(),
                datos.usuario.strip(), datos.contrasena.strip()]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Todos los campos son obligatorios."
        )

    id_usuario = BaseDatos.registrar_usuario(
        nombre=datos.nombre.strip(),
        apellido_paterno=datos.apellido_paterno.strip(),
        apellido_materno=datos.apellido_materno.strip(),
        correo=datos.correo.strip(),
        usuario=datos.usuario.strip(),
        contrasena=datos.contrasena.strip()
    )

    if id_usuario is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El nombre de usuario o correo ya se encuentra registrado."
        )

    return {
        "estatus": "exito",
        "mensaje": "Usuario registrado exitosamente.",
        "id_usuario": id_usuario
    }


@router.post("/api/login")
async def login(datos: UsuarioLogin):
    if not datos.usuario.strip() or not datos.contrasena.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Debe proporcionar usuario y contraseña."
        )

    usuario = BaseDatos.validar_login(datos.usuario.strip(), datos.contrasena.strip())

    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario o contraseña incorrectos."
        )

    return {
        "estatus": "exito",
        "mensaje": f"Bienvenido, {usuario['nombre']}",
        "usuario": usuario
    }


@router.get("/api/video-mask")
async def video_mask(request: Request):
    return stream_video_mesh(request)


@router.get("/video/")
async def video(request: Request):
    return videoPost(request)


@router.post("/api/preprocesar")
async def preprocesar(
    file: UploadFile = File(...),
    filtro: str = Form("GaussBlur"),
    kernel_size: int = Form(1),
    umbral: int = Form(128),
    iter_erode: int = Form(0),
    iter_dilate: int = Form(0)
):
    try:
        content = await file.read()
        img = bytes_to_cv2(content)
        if img is None:
            raise HTTPException(status_code=400, detail="Formato de imagen inválido")

        if filtro == "Binary":
            resultado = vision.aplicar_morfologia_binaria(img, umbral, kernel_size, iter_erode, iter_dilate)
            if len(resultado.shape) == 2:
                resultado = cv2.cvtColor(resultado, cv2.COLOR_GRAY2BGR)
        else:
            resultado = vision.aplicar_filtro_base(img, filtro, kernel_size)

        res_bytes = cv2_to_bytes(resultado)
        return Response(content=res_bytes, media_type="image/png")
    except Exception as ex:
        raise HTTPException(status_code=500, detail=str(ex))


@router.post("/api/ejecutar-algoritmo")
async def ejecutar_algoritmo(
    file_procesada: UploadFile = File(...),
    algoritmo: str = Form(...)
):
    try:
        proc_bytes = await file_procesada.read()
        img_proc = bytes_to_cv2(proc_bytes)

        if img_proc is None:
            raise HTTPException(status_code=400, detail="Error al decodificar imagen.")

        # Ejecuta directamente sobre la imagen procesada recibida
        img_salida, texto_resultado = vision.ejecutar_algoritmo(img_proc, algoritmo)
        salida_bytes = cv2_to_bytes(img_salida)

        return {
            "estatus": "exito",
            "algoritmo": algoritmo,
            "resultado": texto_resultado,
            "imagen_salida_base64": salida_bytes.hex()
        }
    except Exception as ex:
        raise HTTPException(status_code=500, detail=str(ex))


@router.post("/api/guardar-imagen-original")
async def guardar_imagen_original(
    id_usuario: int = Form(...),
    nombre_archivo: str = Form("capture.png"),
    file: UploadFile = File(...)
):
    try:
        contents = await file.read()
        img = bytes_to_cv2(contents)
        if img is None:
            raise HTTPException(status_code=400, detail="Imagen original inválida")

        alto, ancho = img.shape[:2]
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        matriz_pixels = img_rgb.tolist()

        id_img = BaseDatos.guardar_imagen_original(
            id_usuario=id_usuario,
            nombre_archivo=nombre_archivo,
            ancho=ancho,
            alto=alto,
            bytes_original=contents,
            matriz_pixels=matriz_pixels
        )

        if not id_img:
            raise HTTPException(status_code=500, detail="Error al guardar la imagen original en PostgreSQL.")

        return {
            "estatus": "exito",
            "mensaje": f"Imagen original guardada (ID: {id_img})",
            "id_imagen": id_img
        }
    except Exception as ex:
        raise HTTPException(status_code=500, detail=str(ex))


@router.post("/api/guardar-sql")
async def guardar_sql(
    id_usuario: int = Form(...),
    filtro: str = Form(...),
    kernel_size: str = Form("1x1"),
    umbral: int = Form(128),
    iter_erode: int = Form(0),
    iter_dilate: int = Form(0),
    algoritmo: str = Form(...),
    contenido_resultado: str = Form(...),
    id_imagen: Optional[int] = Form(None),
    nombre_archivo: str = Form("capture.png"),
    file: UploadFile = File(...),
    file_original: Optional[UploadFile] = File(None)
):
    try:
        id_img_final = id_imagen if (id_imagen is not None and id_imagen > 0) else None

        # Si aún no se ha guardado la imagen original en imagenes_capturadas y se envió file_original, guardarla primero
        if id_img_final is None and file_original is not None:
            orig_bytes = await file_original.read()
            if orig_bytes:
                img_orig = bytes_to_cv2(orig_bytes)
                if img_orig is not None:
                    alto_o, ancho_o = img_orig.shape[:2]
                    img_orig_rgb = cv2.cvtColor(img_orig, cv2.COLOR_BGR2RGB)
                    matriz_orig = img_orig_rgb.tolist()
                    id_img_final = BaseDatos.guardar_imagen_original(
                        id_usuario=id_usuario,
                        nombre_archivo=nombre_archivo,
                        ancho=ancho_o,
                        alto=alto_o,
                        bytes_original=orig_bytes,
                        matriz_pixels=matriz_orig
                    )

        contents = await file.read()
        img = bytes_to_cv2(contents)
        if img is None:
            raise HTTPException(status_code=400, detail="Imagen inválida")

        alto, ancho = img.shape[:2]
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        matriz_pixels = img_rgb.tolist()

        id_reg = BaseDatos.guardar_registro_procesamiento(
            id_usuario=id_usuario,
            filtro=filtro,
            kernel_size=kernel_size,
            umbral=umbral,
            iter_erode=iter_erode,
            iter_dilate=iter_dilate,
            algoritmo=algoritmo,
            contenido_resultado=contenido_resultado,
            ancho=ancho,
            alto=alto,
            bytes_procesados=contents,
            matriz_pixels=matriz_pixels,
            id_imagen=id_img_final
        )

        if not id_reg:
            raise HTTPException(status_code=500, detail="Error al insertar en la base de datos.")

        return {
            "estatus": "exito",
            "mensaje": f"Registro R{id_reg} almacenado correctamente en PostgreSQL",
            "id_registro": id_reg,
            "id_imagen": id_img_final
        }
    except Exception as ex:
        raise HTTPException(status_code=500, detail=str(ex))


@router.get("/api/consultar-registros")
async def consultar_registros(id_usuario: Optional[int] = None):
    try:
        registros = BaseDatos.listar_registros(id_usuario)
        return {"estatus": "exito", "registros": registros}
    except Exception as ex:
        raise HTTPException(status_code=500, detail=str(ex))


@router.get("/api/registro-imagen/{id_registro}")
async def get_registro_imagen(id_registro: int):
    img_bytes, resultado = BaseDatos.obtener_imagen_registro(id_registro)
    if not img_bytes:
        raise HTTPException(status_code=404, detail="Registro o imagen no encontrada.")
    return Response(content=img_bytes, media_type="image/png")
