import logging
import psycopg
from psycopg.rows import dict_row

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

class BaseDatos:
    _conn = None

    @classmethod
    def conectar(cls, host="localhost", dbname="BDParcial2", user="postgres", password="Root_Hash", port=5432):
        """Abre o reutiliza una conexión a PostgreSQL."""
        if cls._conn is None or cls._conn.closed:
            try:
                conninfo = f"host={host} dbname={dbname} user={user} password={password} port={port}"
                cls._conn = psycopg.connect(conninfo)
                logging.info("Conexión a PostgreSQL establecida exitosamente.")
            except psycopg.Error as e:
                logging.error(f"Error al conectar a PostgreSQL: {e}")
                raise e
        return cls._conn

    @classmethod
    def cerrar_conexion(cls):
        if cls._conn and not cls._conn.closed:
            cls._conn.close()
            logging.info("Conexión a PostgreSQL cerrada.")

    @classmethod
    def registrar_usuario(cls, nombre, apellido_paterno, apellido_materno, correo, usuario, contrasena):
        conn = cls.conectar()
        try:
            with conn.cursor() as cursor:
                query = """
                    INSERT INTO usuarios (nombre, apellido_paterno, apellido_materno, correo, usuario, contrasena)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING id_usuario;
                """
                cursor.execute(query, (nombre, apellido_paterno, apellido_materno, correo, usuario, contrasena))
                id_usuario = cursor.fetchone()[0]
                conn.commit()
                return id_usuario
        except psycopg.errors.UniqueViolation:
            conn.rollback()
            logging.warning(f"El usuario '{usuario}' o correo '{correo}' ya existe.")
            return None
        except psycopg.Error as e:
            conn.rollback()
            logging.error(f"Error al registrar usuario: {e}")
            return None

    @classmethod
    def validar_login(cls, usuario, contrasena):
        conn = cls.conectar()
        try:
            with conn.cursor(row_factory=dict_row) as cursor:
                query = """
                    SELECT id_usuario, nombre, apellido_paterno, apellido_materno, correo, usuario
                    FROM usuarios
                    WHERE usuario = %s AND contrasena = %s;
                """
                cursor.execute(query, (usuario, contrasena))
                return cursor.fetchone()
        except psycopg.Error as e:
            logging.error(f"Error al validar login: {e}")
            return None

    @classmethod
    def guardar_imagen_original(cls, id_usuario, nombre_archivo, ancho, alto, bytes_original, matriz_pixels):
        """
        Inserta la fotografía original en la tabla imagenes_capturadas con su binario (BYTEA)
        y el tensor/matriz completa de píxeles RGB (JSONB).
        """
        conn = cls.conectar()
        try:
            with conn.cursor() as cursor:
                query = """
                    INSERT INTO imagenes_capturadas
                    (id_usuario, nombre_archivo, ancho, alto, imagen_original, matriz_pixeles)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING id_imagen;
                """
                cursor.execute(query, (
                    id_usuario,
                    nombre_archivo,
                    ancho,
                    alto,
                    bytes_original,
                    psycopg.types.json.Jsonb(matriz_pixels)
                ))
                id_img = cursor.fetchone()[0]
                conn.commit()
                logging.info(f"Imagen original '{nombre_archivo}' guardada con ID {id_img}.")
                return id_img
        except psycopg.Error as e:
            conn.rollback()
            logging.error(f"Error al guardar imagen original en BD: {e}")
            return None

    @classmethod
    def guardar_registro_procesamiento(cls, id_usuario, filtro, kernel_size, umbral, iter_erode, iter_dilate,
                                       algoritmo, contenido_resultado, ancho, alto, bytes_procesados, matriz_pixels, id_imagen=None):
        """
        Inserta un nuevo registro en registros_procesamiento con la imagen procesada (BYTEA),
        el tensor completo de píxeles (JSONB) y la llave foránea id_imagen hacia imagenes_capturadas.
        """
        conn = cls.conectar()
        try:
            with conn.cursor() as cursor:
                query = """
                    INSERT INTO registros_procesamiento 
                    (id_usuario, id_imagen, filtro, kernel_size, umbral, iter_erode, iter_dilate, 
                     algoritmo, contenido_resultado, ancho, alto, imagen_procesada, matriz_pixeles)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id_registro;
                """
                cursor.execute(query, (
                    id_usuario, id_imagen, filtro, kernel_size, umbral, iter_erode, iter_dilate,
                    algoritmo, contenido_resultado, ancho, alto,
                    bytes_procesados,
                    psycopg.types.json.Jsonb(matriz_pixels)
                ))
                id_reg = cursor.fetchone()[0]
                conn.commit()
                return id_reg
        except psycopg.Error as e:
            conn.rollback()
            logging.error(f"Error al guardar registro en BD: {e}")
            return None

    @classmethod
    def listar_registros(cls, id_usuario=None):
        """Consulta los registros procesados para la Ventana 4."""
        conn = cls.conectar()
        try:
            with conn.cursor(row_factory=dict_row) as cursor:
                if id_usuario:
                    query = """
                        SELECT id_registro, id_usuario, filtro, kernel_size, umbral, 
                               iter_erode, iter_dilate, algoritmo, contenido_resultado, 
                               fecha_procesamiento
                        FROM registros_procesamiento
                        WHERE id_usuario = %s
                        ORDER BY id_registro DESC;
                    """
                    cursor.execute(query, (id_usuario,))
                else:
                    query = """
                        SELECT id_registro, id_usuario, filtro, kernel_size, umbral, 
                               iter_erode, iter_dilate, algoritmo, contenido_resultado, 
                               fecha_procesamiento
                        FROM registros_procesamiento
                        ORDER BY id_registro DESC;
                    """
                    cursor.execute(query)
                return cursor.fetchall()
        except psycopg.Error as e:
            logging.error(f"Error al listar registros: {e}")
            return []

    @classmethod
    def obtener_imagen_registro(cls, id_registro):
        """Obtiene los bytes binarios de la imagen procesada."""
        conn = cls.conectar()
        try:
            with conn.cursor() as cursor:
                cursor.execute("SELECT imagen_procesada, contenido_resultado FROM registros_procesamiento WHERE id_registro = %s;", (id_registro,))
                row = cursor.fetchone()
                if row:
                    return bytes(row[0]), row[1]
                return None, None
        except psycopg.Error as e:
            logging.error(f"Error al obtener imagen de registro: {e}")
            return None, None
