# Guía Maestra del Proyecto y Manual para el Reporte del Examen (2do Parcial - Visión Artificial)

Este documento explica de principio a fin la arquitectura, el fundamento matemático, las decisiones de ingeniería y el funcionamiento interno del sistema desarrollado para el **Examen del Segundo Parcial de Fundamentos de Inteligencia Artificial / Visión Artificial**.

Está diseñado con tres propósitos:
1. **Guía de redacción para el reporte académico:** Contiene el marco teórico, las ecuaciones en formato matemático ($\LaTeX$), la metodología y la explicación de la arquitectura.
2. **Guía de estudio y defensa oral/técnica:** Explica **qué** hace cada archivo, **cómo** se comunican entre sí y **por qué** se programó de esa manera.
3. **Justificación de adaptación de los códigos de clase:** Demuestra cómo los scripts vistos en clase (`25.-Blobs.py`, `27.- Bordes.py`, `29.- OCR.py`, `30.- QR.py`, `36.- Caritas.py`) constituyen el núcleo algorítmico del sistema, explicando técnicamente por qué no podían simplemente "copiarse y pegarse", sino que debieron transformarse en servicios modulares.

---

## 1. Arquitectura General del Sistema

El proyecto implementa una **Arquitectura Cliente-Servidor Desacoplada en 3 Capas**:

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                    CAPA DE PRESENTACIÓN (FRONTEND - C#)                      │
│                  Avalonia UI (.NET 10) - Patrón de Vistas                    │
│                                                                              │
│  [1. FormLogin] ──► [2. FormCaptura] ──► [3. FormProcesamiento] ──► [4. FormConsulta] │
│        │                   │                      │                        │ │
│        ▼                   ▼                      ▼                        ▼ │
│  ┌─────────────────────────────────────────────────────────────────────────┐ │
│  │               ApiService.cs (Cliente HTTP Asíncrono)                    │ │
│  └───────────────────────────────────┬─────────────────────────────────────┘ │
└──────────────────────────────────────┼───────────────────────────────────────┘
                                       │ Peticiones HTTP REST (Multipart / JSON)
                                       │ y Streams MJPEG (multipart/x-mixed-replace)
                                       ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│                 CAPA DE LÓGICA Y VISIÓN (BACKEND - PYTHON)                   │
│                     FastAPI + Uvicorn (Puerto 8000)                          │
│                                                                              │
│  • API.py (Enrutador de Endpoints REST y Streaming)                          │
│  • modules/face_mesh.py      ──► MediaPipe Face Mesh (Teselación 468 pts)    │
│  • modules/videoCapture.py   ──► OpenCV VideoCapture(2) (Cámara USB Celular) │
│  • modules/vision_pipeline.py──► 8 Filtros + Morfología + 4 Algoritmos       │
│  • bd.py                     ──► Capa de Acceso a Datos (Psycopg 3)          │
└──────────────────────────────────────┬───────────────────────────────────────┘
                                       │ Protocolo TCP/IP (Puerto 5432)
                                       ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│                    CAPA DE PERSISTENCIA (BASE DE DATOS)                      │
│                       PostgreSQL (vision_artificial_2)                       │
│                                                                              │
│  • Tabla: usuarios (3NF - Nombre y Apellidos atómicos)                       │
│  • Tabla: imagenes_capturadas (BYTEA + Matriz JSONB)                         │
│  • Tabla: registros_procesamiento (Parámetros + Resultado + BYTEA + JSONB)   │
└──────────────────────────────────────────────────────────────────────────────┘
```

### ¿Por qué esta arquitectura?
1. **Separación de responsabilidades (SoC):** C# se encarga exclusivamente de la experiencia de usuario (ventanas, eventos, modales, renderizado de bitmaps), mientras que Python ejecuta el procesamiento matricial pesado con `NumPy`, `OpenCV`, `MediaPipe` y `PyTorch/EasyOCR`.
2. **Persistencia centralizada en el Backend:** El frontend no expone credenciales de base de datos ni depende de drivers SQL pesados; envía los datos al backend Python y éste gestiona las transacciones de forma segura mediante `psycopg`.
3. **Persistencia en Memoria (Lazy Loading de Modelos):** Al mantener a Python corriendo como un servidor FastAPI, modelos pesados como el lector de **EasyOCR** o el grafo de **MediaPipe** se cargan en memoria RAM/VRAM una sola vez, evitando tiempos de espera de 5 a 10 segundos cada vez que el usuario aplica un filtro.

---

## 2. Fundamento Matemático y Ecuaciones Utilizadas

Esta sección contiene todas las fórmulas matemáticas que sustentan los filtros, transformaciones morfológicas y algoritmos de análisis del proyecto.

### 2.1 Convolución Espacial Discreta 2D
La base de los filtros espaciales (`Blur`, `GaussBlur`, `Filter2D`, `Sobel`, `Laplacian`) es la operación de **convolución discreta bidimensional** entre una imagen de entrada $I(x, y)$ y un núcleo o **kernel** $K$ de tamaño impar $k \times k$ (donde $k = 2a + 1$, garantizando un píxel central simétrico):

$$G(x, y) = (I * K)(x, y) = \sum_{i=-a}^{a} \sum_{j=-a}^{a} I(x - i, y - j) \cdot K(i, j)$$

> **Justificación del tamaño impar ($1\times1, 3\times3, 5\times5, \dots$):** Un kernel debe tener dimensiones impares para poseer una coordenada central única $(0,0)$ sobre la cual anclar el píxel destino $(x,y)$ sin producir desplazamientos de fase (shift) en la imagen resultante.

---

### 2.2 Filtros de Suavizado / Pasa-Bajas (Reducción de Ruido)

#### A) Filtro Promedio (`Blur` / Box Filter)
Sustituye cada píxel por la media aritmética de sus vecinos dentro de la ventana $k \times k$. Todos los coeficientes del kernel tienen el mismo peso:

$$K_{\text{blur}} = \frac{1}{k \cdot k} \begin{bmatrix} 1 & 1 & \cdots & 1 \\ 1 & 1 & \cdots & 1 \\ \vdots & \vdots & \ddots & \vdots \\ 1 & 1 & \cdots & 1 \end{bmatrix}_{k \times k}$$

$$G(x, y) = \frac{1}{k^2} \sum_{i=-a}^{a} \sum_{j=-a}^{a} I(x + i, y + j)$$

#### B) Filtro Gaussiano (`GaussBlur`)
Pondera los píxeles vecinos siguiendo una campana de distribución normal bidimensional, dando mayor importancia al píxel central y reduciendo el efecto de bordes cuadrados (*ringing*) propio del filtro promedio:

$$G_{\sigma}(x, y) = \frac{1}{2\pi\sigma^2} \exp\left( -\frac{x^2 + y^2}{2\sigma^2} \right)$$

En OpenCV (`cv2.GaussianBlur(img, (k, k), 0)`), cuando $\sigma = 0$, la desviación estándar se calcula automáticamente a partir del tamaño del kernel $k$:

$$\sigma = 0.3 \cdot \left( \frac{k - 1}{2} - 1 \right) + 0.8$$

#### C) Convolución Lineal General (`Filter2D`)
Aplica la correlación lineal directa de una matriz normalizada definida explícitamente en código mediante `np.ones((k, k), np.float32) / (k * k)`:

$$G(x, y) = \sum_{i=0}^{k-1} \sum_{j=0}^{k-1} I\left(x + i - \lfloor k/2 \rfloor, \, y + j - \lfloor k/2 \rfloor\right) \cdot K(i, j)$$

---

### 2.3 Filtros de Gradiente y Bordes / Pasa-Altas

#### D) Operador de Sobel (`Sobel`)
Aproxima la primera derivada direccional de la intensidad de la imagen combinando diferenciación con suavizado gaussiano. Calcula las derivadas parciales en los ejes horizontal ($G_x$) y vertical ($G_y$):

Para el caso base $3 \times 3$:

$$G_x = \begin{bmatrix} -1 & 0 & +1 \\ -2 & 0 & +2 \\ -1 & 0 & +1 \end{bmatrix} * I, \qquad G_y = \begin{bmatrix} -1 & -2 & -1 \\ 0 & 0 & 0 \\ +1 & +2 & +1 \end{bmatrix} * I$$

En nuestro proyecto se calculan ambas componentes en precisión flotante de 64 bits (`cv2.CV_64F`) para no perder derivadas negativas, y luego se obtiene la **Magnitud Euclidiana del Gradiente**:

$$|\nabla I(x, y)| = \sqrt{G_x(x, y)^2 + G_y(x, y)^2}$$

Finalmente, se convierte a 8 bits sin signo (`uint8`) mediante saturación escalada:

$$I_{\text{out}}(x, y) = \min\left(255, \, \text{round}\left(|\nabla I(x, y)|\right)\right)$$

#### E) Operador Laplaciano (`Laplacian`)
Es un operador isotrópico de **segunda derivada** que detecta cambios rápidos de intensidad en cualquier dirección (cruces por cero):

$$\nabla^2 I(x, y) = \frac{\partial^2 I}{\partial x^2} + \frac{\partial^2 I}{\partial y^2}$$

En su aproximación discreta discreta estándar:

$$\nabla^2 I(x, y) \approx I(x+1, y) + I(x-1, y) + I(x, y+1) + I(x, y-1) - 4I(x, y)$$

#### F) Detector de Bordes de Canny (`Canny`)
Algoritmo multietapa óptimo para detección de bordes:
1. Reducción de ruido con filtro Gaussiano.
2. Cálculo de magnitud $|\nabla I|$ y ángulo del gradiente $\theta = \arctan(G_y / G_x)$ con apertura de Sobel $k$.
3. **Supresión de no-máximos:** Adelgaza los bordes conservando solo los máximos locales en la dirección del gradiente.
4. **Umbralización por histéresis** con dos umbrales ($T_{\text{min}} = 50, T_{\text{max}} = 150$):
   $$\text{Borde}(x, y) = \begin{cases} \text{Fuerte (255)} & \text{si } |\nabla I(x,y)| \ge T_{\text{max}} \\ \text{Débil (conectado)} & \text{si } T_{\text{min}} \le |\nabla I(x,y)| < T_{\text{max}} \text{ y toca un borde fuerte} \\ \text{Suprimido (0)} & \text{si } |\nabla I(x,y)| < T_{\text{min}} \end{cases}$$

#### G) Sustracción de Fondo / Paso Alto (`Substract`)
Extrae las componentes de alta frecuencia (bordes y detalles finos) restando de la imagen original una versión suavizada de baja frecuencia $I_{\text{suave}} = I * G_{\sigma}$:

$$D(x, y) = |I(x, y) - (I * G_{\sigma})(x, y)|$$

$$I_{\text{sub}}(x, y) = \text{saturate\_cast}_{\text{uint8}}\left( \alpha \cdot D(x, y) \right) \quad \text{con } \alpha = 4.0$$

> **Nota técnica importante para el reporte:** Si se aplicara una resta aritmética simple `cv2.subtract(I, I_suave)` en enteros sin signo de 8 bits (`uint8`), todo píxel donde $I(x,y) \le I_{\text{suave}}(x,y)$ se truncaría a $0$, y las pequeñas variaciones positivas (de $1$ a $5$ niveles de gris) serían invisibles al ojo humano, dejando la imagen completamente negra. Al usar la diferencia absoluta `cv2.absdiff` con ganancia $\alpha = 4.0$, se conserva toda la energía del borde.

---

### 2.4 Binarización y Morfología Matemática (`Binary`)

#### H) Umbralización Binaria (Thresholding)
Convierte una imagen en escala de grises $I_{\text{gray}}(x, y) \in [0, 255]$ en una imagen lógica binaria $B(x, y) \in \{0, 255\}$ dado un umbral $T \in [0, 255]$ (por defecto $T = 128$):

$$B(x, y) = \begin{cases} 255 & \text{si } I_{\text{gray}}(x, y) > T \\ 0 & \text{si } I_{\text{gray}}(x, y) \le T \end{cases}$$

#### I) Erosión Morfológica (`Erode`)
Dado un conjunto binario (imagen) $A$ y un elemento estructurante (kernel) $K$ de tamaño $k \times k$, la erosión encoge o adelgaza las regiones blancas. Un píxel permanece blanco ($255$) sí y solo sí todos los píxeles bajo el kernel $K$ son blancos:

$$(A \ominus K)(x, y) = \min_{(i, j) \in K} A(x + i, y + j)$$

Aplicada $n$ iteraciones (`iter_erode`), elimina ruido de puntos blancos aislados ("sal") y separa objetos que se tocan ligeramente.

#### J) Dilatación Morfológica (`Dilate`)
Operación dual a la erosión. Expande las regiones blancas: basta con que al menos un píxel bajo el kernel $K$ sea blanco para que el píxel central se vuelva blanco:

$$(A \oplus K)(x, y) = \max_{(i, j) \in K} A(x - i, y - j)$$

Aplicada $m$ iteraciones (`iter_dilate`), rellena agujeros negros internos ("pimienta") y une trazos fragmentados (muy útil en caracteres de texto para OCR o códigos QR).

---

### 2.5 Algoritmos de Análisis y Extracción de Contenido

1. **Conteo de Blobs (Etiquetado de Componentes Conexas):**
   Particiona la imagen binaria $B(x,y)$ en subconjuntos disjuntos de píxeles activos conectados por vecindad-8 ($N_8$). El número total de objetos es:
   $$N_{\text{blobs}} = N_{\text{etiquetas}} - 1 \quad (\text{descontando la etiqueta } 0 \text{ del fondo})$$
   El centroide $(\bar{x}_c, \bar{y}_c)$ de cada componente $C_c$ con área $M_{00} = |C_c|$ se calcula mediante momentos geométricos de primer orden:
   $$\bar{x}_c = \frac{M_{10}}{M_{00}} = \frac{\sum_{(x,y) \in C_c} x}{|C_c|}, \qquad \bar{y}_c = \frac{M_{01}}{M_{00}} = \frac{\sum_{(x,y) \in C_c} y}{|C_c|}$$

2. **Detección de Bordes / Contornos (`findContours`):**
   Aplica el algoritmo topológico de **Suzuki y Abe (1985)** en modo `RETR_EXTERNAL` (recuperando únicamente los contornos exteriores extremos sin huecos hijos) y compresión geométrica `CHAIN_APPROX_SIMPLE` (almacenando solo los vértices extremos de cada segmento rectilíneo).

---

## 3. Justificación: Cómo los Códigos de Clase Sirven de Base y Por Qué No se Copiaron y Pegaron

Una parte esencial de la evaluación es comprender cómo evolucionaron los scripts académicos de la carpeta `codigosPYVistosClase/` hacia el sistema final.

### Tabla Comparativa de Evolución

| Script visto en clase | Qué hacía originalmente | Limitaciones para una App Real | Cómo se adaptó en el Proyecto Final |
| :--- | :--- | :--- | :--- |
| **`36.- Caritas.py`** | Abría `cv2.VideoCapture(0)`, procesaba `FaceMesh` con confianza `0.7`, dibujaba `FACEMESH_TESSELATION` y mostraba ventana nativa con `cv2.imshow`. | `cv2.imshow` abre una ventana externa de OpenCV que bloquea el hilo principal con `while(True)` y no puede incrustarse dentro de un control de C#. | Se trasladó la configuración exacta (`max_num_faces=1`, `min_detection_confidence=0.7`, `FACEMESH_TESSELATION`) a `modules/face_mesh.py`, cambiando `cv2.imshow` por codificación de buffers JPEG en memoria (`cv2.imencode('.jpg')`) emitidos por un generador asíncrono HTTP (`yield b'--frame...'`). |
| **`25.-Blobs.py`** | Leía una ruta fija (`.../Images/1.jpg`), aplicaba `GaussianBlur(25,25)`, `threshold(128)`, `erode` (95 iteraciones), `dilate` (1 iteración), contaba con `connectedComponents` y graficaba con `plt.show()`. | Tenía rutas y parámetros *hardcodeados* (fijos en código). Si cambiaba la iluminación o el objeto, había que editar el `.py` a mano. | Se desacopló en `vision_pipeline.py`: el filtro Gaussiano, el umbral, el kernel y las iteraciones de erosión/dilatación ahora llegan como variables desde los modales de C#, y `connectedComponentsWithStats` además dibuja los centroides rojos y el conteo sobre la imagen para devolverla a C#. |
| **`27.- Bordes.py`** | Leía `Naranjas.jfif`, binarizó, erosionó y aplicó `cv2.findContours(erosion.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)`, dibujando con `cv2.drawContours` y `cv2.putText`. | Dependía de `matplotlib` (`plt.show()`) para mostrar resultados y no guardaba nada en base de datos. | En `ejecutar_algoritmo(..., "Bordes")` se usa exactamente la misma llamada a `findContours`, `drawContours` en verde `(0,255,0)` y `putText`, pero recibiendo la matriz preprocesada en tiempo real desde la interfaz. |
| **`29.- OCR.py`** | Instanciaba `easyocr.Reader(['es', 'en'])`, ejecutaba `readtext()` e imprimía las cadenas en consola (`print([x[1] for x in textBin])`). | Instanciar `easyocr.Reader` en cada ejecución tarda varios segundos en cargar los pesos de PyTorch; además solo imprimía en terminal sin mostrarlo en la GUI. | En `vision_pipeline.py` se implementó un patrón *Singleton / Lazy Loader* (`get_ocr_reader()`) que carga el modelo una única vez. Extrae `[res[1] for res in results]`, dibuja los polígonos delimitadores (bounding boxes) sobre la imagen y retorna el texto en JSON para el campo `Cont. de la Img`. |
| **`30.- QR.py`** | Usaba `cv2.QRCodeDetector()`, llamaba a `detectAndDecodeMulti(imagen)` y dibujaba el polígono con `cv2.polylines(imagen, [pts], True, (0,255,0), 2)`. | Solo funcionaba con una imagen estática en disco (`qr.jpg`). | Se integró el mismo bloque `detectAndDecodeMulti` y `cv2.polylines` dentro del pipeline dinámico para decodificar cualquier QR capturado con la cámara del celular o preprocesado. |

### Resumen de las 4 razones por las que NO se pudo copiar y pegar tal cual:
1. **Eliminación de funciones bloqueantes de UI (`cv2.imshow` y `plt.show`):** Cuando un backend web (FastAPI) ejecuta `cv2.imshow` o `plt.show`, el servidor se congela esperando a que alguien presione una tecla en una ventana local. En su lugar, todas las matrices `numpy.ndarray` se serializan a arreglos de bytes PNG/JPEG en memoria RAM (`cv2.imencode`) y viajan por HTTP hacia C#.
2. **Parametrización Dinámica vs. Constantes Fijas:** En los scripts de clase los kernels `(25,25)` o iteraciones `iterations=95` eran constantes fijas. En el examen, el usuario controla el tamaño del kernel ($1\times1, 3\times3, 5\times5, \dots$), el umbral y las iteraciones desde las subventanas modales de C#.
3. **Encadenamiento de Estados (Pipeline Acumulativo):** En clase cada script hacía todo de golpe en un orden fijo. En nuestra aplicación el usuario decide el orden (por ejemplo: primero `GaussBlur`, luego `Binary`, luego `Erode`, o bien `Sobel` $\rightarrow$ `Binary`).
4. **Persistencia Transaccional en PostgreSQL:** Los scripts de clase descartaban los datos al cerrar la ventana. Nuestro sistema extrae la matriz RGB (`img_rgb.tolist()`), el binario de la imagen y el resultado textual del algoritmo para almacenarlos permanentemente en PostgreSQL.

---

## 4. Explicación Detallada del Código por Capas

### 4.1 Capa de Base de Datos (`2DO_Parcial/BD/BDFIA2.sql` y `backend/bd.py`)

* **Normalización en Tercera Forma Normal (3NF):**
  En la tabla `usuarios`, el nombre completo se separó atómicamente en `nombre`, `apellido_paterno` y `apellido_materno`. Unir los apellidos en un solo campo violaría la Primera Forma Normal (1NF) por introducir atributos compuestos no atómicos y dificultaría las búsquedas indexadas.
* **Almacenamiento Dual de Imágenes (`BYTEA` + `JSONB`):**
  En la tabla `registros_procesamiento` se guardan dos representaciones de la imagen:
  - `imagen_procesada BYTEA`: Almacena el flujo binario comprimido en PNG. Permite que la **Ventana 4 (`FormConsulta`)** descargue y renderice la imagen en milisegundos.
  - `matriz_pixeles JSONB`: Almacena el tensor tridimensional `[Alto][Ancho][3]` con los valores numéricos $[R, G, B]$ de cada píxel, permitiendo auditoría matemática directa desde consultas SQL en PostgreSQL.
* **Integridad Referencial y de Dominio:**
  Se incluyeron restricciones `CHECK` (`chk_filtro` y `chk_algoritmo`) para impedir a nivel de motor de base de datos que se inserten nombres de filtros o algoritmos inválidos.

---

### 4.2 Capa Backend en Python (`2DO_Parcial/backend/`)

1. **`main.py`:**
   - Inicializa la aplicación `FastAPI`, configura el middleware `CORS` y gestiona el ciclo de vida de la conexión a PostgreSQL (`startup` abre la conexión con `BaseDatos.conectar()`, `shutdown` la cierra limpiamente).
2. **`modules/face_mesh.py` (Módulo Máscara - Ventana 1):**
   - Función `video_mesh_gen(request)`: Abre la webcam de la PC (`cv2.VideoCapture(0)`), convierte cada fotograma de BGR a RGB y lo procesa con `mp_face_mesh.FaceMesh`.
   - Si detecta un rostro (`resultados.multi_face_landmarks`), dibuja sobre la matriz los 468 puntos interconectados mediante triángulos (`FACEMESH_TESSELATION`).
   - Empaqueta cada fotograma con cabeceras MIME `multipart/x-mixed-replace; boundary=frame` para formar un stream de video continuo.
3. **`modules/videoCapture.py` (Módulo Captura USB - Ventana 2):**
   - Abre directamente `cv2.VideoCapture(2)`, que corresponde al dispositivo de video V4L2 generado al conectar el teléfono celular por cable USB (cero consumo de datos y baja latencia).
4. **`modules/vision_pipeline.py` (Motor Matemático - Ventana 3):**
   - `aplicar_filtro_base(img, filtro, k_size)`: Valida que el kernel sea siempre impar (`k = max(1, k_size if k_size % 2 != 0 else k_size + 1)`) y aplica el filtro seleccionado.
   - `aplicar_morfologia_binaria(img, umbral, k_size, iter_erode, iter_dilate)`: Convierte a escala de grises, binariza con `cv2.threshold`, construye el elemento estructurante `np.ones((k, k), np.uint8)` y aplica secuencialmente `cv2.erode` y `cv2.dilate`.
   - `ejecutar_algoritmo(img_proc, algoritmo)`: Recibe la imagen **ya preprocesada**, ejecuta el algoritmo (`Blobs`, `Bordes`, `OCR` o `QR`), anota visualmente los hallazgos sobre la imagen y devuelve tanto la imagen anotada como el texto descriptivo del resultado.
5. **`API.py`:**
   - Expone los 9 endpoints que comunican a C# con Python:
     - `POST /api/registro` y `POST /api/login`
     - `GET /api/video-mask` y `GET /video/`
     - `POST /api/preprocesar` y `POST /api/ejecutar-algoritmo`
     - `POST /api/guardar-sql`, `GET /api/consultar-registros` y `GET /api/registro-imagen/{id_registro}`

---

### 4.3 Capa Frontend en C# Avalonia (`2DO_Parcial/frontend/`)

1. **Decodificación del Stream de Video en C# (`FormLogin.axaml.cs` y `FormCaptura.axaml.cs`):**
   - ¿Cómo lee C# un video enviado desde Python sin usar librerías externas pesadas?
   - Todo archivo o fotograma JPEG comienza a nivel binario con los dos bytes mágicos **SOI (Start of Image): `0xFF, 0xD8`** y termina con los dos bytes **EOI (End of Image): `0xFF, 0xD9`**.
   - El método `ReadVideoStreamAsync` lee el flujo HTTP en bloques de bytes, busca los índices de `0xFF 0xD8` y `0xFF 0xD9` (`FindJpegHeader` y `FindJpegFooter`), recorta exactamente los bytes de ese fotograma, los envuelve en un `MemoryStream` y actualiza `MainDisplayImage.Source = new Bitmap(frameStream)` dentro del hilo gráfico (`Dispatcher.UIThread.InvokeAsync`).

2. **Ventana 2: Vista Única Conmutable (`FormCaptura`):**
   - Maneja una bandera booleana `_isFrozen`. Mientras `_isFrozen == false`, el visor muestra los fotogramas de la cámara del celular en tiempo real y guarda en memoria el último arreglo de bytes válido (`_currentLiveBytes`).
   - Al presionar **`Tomar Foto`**, `_isFrozen` pasa a `true`, se vuelcan los bytes a disco con `File.WriteAllBytes(_selectedFilePath, _currentLiveBytes)`, se congela la vista y se habilita tanto la opción de **`Tomar Otra Foto`** como el botón **`Preprocesamiento ➔`**.

3. **Ventana 3: Pipeline Acumulativo y Preservación Pre-Binaria (`FormProcesamiento`):**
   - **Lógica Acumulativa:** La variable `_currentProcessedBytes` inicia con los bytes de la foto original. Cuando el usuario aplica un `GaussBlur (5x5)` desde `KernelModalWindow` (presionando **`Aplicar`**), `_currentProcessedBytes` se actualiza con la imagen suavizada. Si luego aplica `Sobel (3x3)`, el filtro de Sobel se calcula **sobre la imagen que ya tenía GaussBlur**.
   - **¿Por qué existe `_preBinaryBaseBytes`?**
     Cuando una imagen se binariza, sus píxeles solo tienen dos valores posibles: `0` (negro) o `255` (blanco). Si el usuario abriera la ventana `Morphology` y cambiara el umbral de `128` a `150` aplicándolo sobre la imagen que *ya es blanca y negra*, el resultado no cambiaría en absoluto (porque `0` sigue siendo menor a `150` y `255` sigue siendo mayor a `150`), volviéndose negra únicamente al llegar a `255`.
     Para solucionar esto con rigor matemático, al seleccionar `Binary` se guarda en `_preBinaryBaseBytes` una copia de la imagen en el estado exacto previo a binarizar. Así, cada vez que el usuario ajusta el `Umbral`, `Kernel`, `Erode` o `Dilate`, la operación morfológica se recalcula limpiamente sobre `_preBinaryBaseBytes`, mostrando los cambios de umbralización en tiempo real.
   - **Reinicio Limpio (`BtnReset_Click`):** Restaura `_currentProcessedBytes = _originalBytes`, limpia el historial del pipeline y devuelve todos los selectores (incluyendo `Algoritmos`) a su estado inicial *"sin selección"*.

4. **Ventana 4: Consulta de Registros (`FormConsulta`):**
   - Al abrirse, solicita a `/api/consultar-registros` la lista de ejecuciones guardadas y las enlaza al `ListBox` generando los identificadores `R1`, `R2`, `R3`, etc. (`CodigoRegistro => $"R{IdRegistro}"`).
   - Al seleccionar cualquier registro de la lista, invoca `ObtenerImagenRegistroAsync(reg.IdRegistro)`, reconstruye el `Bitmap` desde el campo `BYTEA` de PostgreSQL (`Img Process`) y muestra el resultado del algoritmo en `Cont. de la Img`.

---

## 5. Recetas de Secuencias Lógicas para Demostración en el Examen

Durante la evaluación práctica, el profesor calificará que el orden de los filtros tenga sentido físico según el objeto capturado y el algoritmo elegido:

1. **Caso 1: Conteo de Fichas / Monedas / Puntos (`Blobs`)**
   - **Secuencia recomendada:**
     1. Seleccionar **`GaussBlur`** con kernel **`5x5`** o **`7x7`** $\rightarrow$ *Elimina brillos y textura de la mesa.*
     2. Seleccionar **`Binary`** y abrir su botón **`[BTN]` (Morphology)**:
        - Ajustar **`Umbral`** hasta que las fichas/puntos queden blancos y el fondo negro.
        - Incrementar **`Erode`** (y/o el **`Kernel`** de morfología) si dos fichas están tocándose para separarlas.
     3. En **Algoritmos**, seleccionar **`Blobs`** $\rightarrow$ *Contará exactamente cada componente conexa y marcará su centro en rojo.*
     4. Presionar **`Guardar SQL`** y verificar en **`Consultar`**.

2. **Caso 2: Conteo de Contornos / Figuras (`Bordes`)**
   - **Secuencia recomendada:**
     1. Seleccionar **`Blur`** o **`GaussBlur`** (`3x3` o `5x5`) para suavizar ruido.
     2. Opcionalmente aplicar **`Canny`** o **`Binary`** con **`Dilate`** para cerrar huecos en el perímetro.
     3. En **Algoritmos**, seleccionar **`Bordes`** $\rightarrow$ *Trazará el contorno exterior en verde e indicará el número de objetos.*

3. **Caso 3: Lectura de Texto en Etiquetas (`OCR`)**
   - **Secuencia recomendada:**
     1. Aplicar **`GaussBlur (3x3)`** suave o pasar directamente a **`Binary`** ajustando el **`Umbral`** para maximizar el contraste de las letras frente al fondo.
     2. Si las letras están muy delgadas o cortadas, usar 1 iteración de **`Erode`** o **`Dilate`** según el color de la fuente.
     3. En **Algoritmos**, seleccionar **`OCR`** $\rightarrow$ *Extraerá la cadena de texto con EasyOCR y enmarcará las palabras en azul.*

4. **Caso 4: Lectura de Código QR (`QR`)**
   - **Secuencia recomendada:**
     1. Con la imagen limpia (o con un **`GaussBlur 3x3`** ligero si hay ruido de cámara), seleccionar directamente el algoritmo **`QR`**.
     2. *Nota:* No aplicar un `Blur` excesivo (ej. $15\times15$) ni `Sobel` antes de leer un QR, ya que destruiría los módulos cuadrados de alineación del código.

