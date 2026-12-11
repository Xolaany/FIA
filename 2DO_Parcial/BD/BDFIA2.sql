-- ============================================================================
-- BASE DE DATOS: EXAMEN 2DO PARCIAL - VISIÓN ARTIFICIAL (FIA)
-- ============================================================================

-- Crear base de datos para el segundo parcial
-- CREATE DATABASE vision_artificial_2p;
-- \c vision_artificial_2p;
drop schema public cascade;

create schema public;
-- 1. TABLA: usuarios (Atómico / Cumple Formas Normales 1NF, 2NF, 3NF)
CREATE TABLE IF NOT EXISTS usuarios (
    id_usuario SERIAL PRIMARY KEY,
    nombre VARCHAR(50) NOT NULL,
    apellido_paterno VARCHAR(50) NOT NULL,
    apellido_materno VARCHAR(50) NOT NULL,
    correo VARCHAR(100) NOT NULL UNIQUE,
    usuario VARCHAR(50) NOT NULL UNIQUE,
    contrasena VARCHAR(255) NOT NULL,
    fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. TABLA: imagenes_capturadas
-- Almacena la fotografía original tomada desde la cámara (FormCaptura)
-- Incluye tanto el binario (BYTEA) como la matriz numérica de píxeles (JSONB)
CREATE TABLE IF NOT EXISTS imagenes_capturadas (
    id_imagen SERIAL PRIMARY KEY,
    id_usuario INT NOT NULL,
    nombre_archivo VARCHAR(150) NOT NULL,
    ancho INT NOT NULL,
    alto INT NOT NULL,
    fecha_captura TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    imagen_original BYTEA,
    matriz_pixeles JSONB NOT NULL,                      -- Matriz de píxeles RGB original
    CONSTRAINT fk_usuario_captura
        FOREIGN KEY (id_usuario)
        REFERENCES usuarios(id_usuario)
        ON DELETE CASCADE
);

-- 3. TABLA: registros_procesamiento
-- Almacena las imágenes procesadas y el contenido obtenido tras la aplicación
-- de los filtros (8 filtros + kernels + morfología) y los algoritmos finales (Blobs, Bordes, OCR, QR).
CREATE TABLE IF NOT EXISTS registros_procesamiento (
    id_registro SERIAL PRIMARY KEY,
    id_usuario INT NOT NULL,
    id_imagen INT,                                      -- Referencia opcional a la foto original capturada
    filtro VARCHAR(50) NOT NULL,                        -- GaussBlur, Blur, Laplacian, Canny, Filter2D, Sobel, Substract, Binary
    kernel_size VARCHAR(10) DEFAULT '1x1',              -- 1x1, 3x3, 5x5, 7x7, 9x9
    umbral INT DEFAULT 128,                             -- Threshold para binarización
    iter_erode INT DEFAULT 0,                           -- Iteraciones de Erosión
    iter_dilate INT DEFAULT 0,                          -- Iteraciones de Dilatación
    algoritmo VARCHAR(50) NOT NULL,                     -- Blobs, Bordes, OCR, QR
    contenido_resultado TEXT NOT NULL,                  -- Resultado/dato obtenido: conteo de blobs, bordes detectados, texto OCR o texto QR
    ancho INT NOT NULL,
    alto INT NOT NULL,
    imagen_procesada BYTEA NOT NULL,                    -- Img Process en formato binario para despliegue rápido
    matriz_pixeles JSONB NOT NULL,                      -- Matriz de píxeles resultante del procesamiento
    fecha_procesamiento TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_usuario_procesamiento
        FOREIGN KEY (id_usuario)
        REFERENCES usuarios(id_usuario)
        ON DELETE CASCADE,
    CONSTRAINT fk_imagen_procesamiento
        FOREIGN KEY (id_imagen)
        REFERENCES imagenes_capturadas(id_imagen)
        ON DELETE SET NULL,
    CONSTRAINT chk_filtro
        CHECK (
            filtro IN (
                'GaussBlur',
                'Blur',
                'Laplacian',
                'Canny',
                'Filter2D',
                'Sobel',
                'Substract',
                'Binary'
            )
        ),
    CONSTRAINT chk_algoritmo
        CHECK (
            algoritmo IN (
                'Blobs',
                'Bordes',
                'OCR',
                'QR'
            )
        )
);

-- Índices para optimizar las consultas del FormConsulta (R1, R2, R3...)
CREATE INDEX IF NOT EXISTS idx_reg_usuario ON registros_procesamiento(id_usuario);
CREATE INDEX IF NOT EXISTS idx_reg_fecha ON registros_procesamiento(fecha_procesamiento DESC);
