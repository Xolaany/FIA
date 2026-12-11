import cv2
import numpy as np
import base64
import json

_ocr_reader = None

def get_ocr_reader():
    global _ocr_reader
    if _ocr_reader is None:
        import easyocr
        _ocr_reader = easyocr.Reader(['es', 'en'], gpu=True)
    return _ocr_reader

def aplicar_filtro_base(img, filtro: str, k_size: int = 1):
    k = max(1, k_size if k_size % 2 != 0 else k_size + 1)
    es_color = len(img.shape) == 3
    img_gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if es_color else img

    if filtro == "GaussBlur":
        if k == 1:
            return img.copy()
        return cv2.GaussianBlur(img, (k, k), 0)

    elif filtro == "Blur":
        if k == 1:
            return img.copy()
        return cv2.blur(img, (k, k))

    elif filtro == "Laplacian":
        lap = cv2.Laplacian(img_gray, cv2.CV_64F, ksize=min(k, 31))
        lap = cv2.convertScaleAbs(lap)
        return cv2.cvtColor(lap, cv2.COLOR_GRAY2BGR)

    elif filtro == "Canny":
        canny = cv2.Canny(img_gray, 50, 150, apertureSize=min(max(k, 3), 7))
        return cv2.cvtColor(canny, cv2.COLOR_GRAY2BGR)

    elif filtro == "Filter2D":
        kernel = np.ones((k, k), np.float32) / (k * k)
        return cv2.filter2D(img, -1, kernel)

    elif filtro == "Sobel":
        sobelx = cv2.Sobel(img_gray, cv2.CV_64F, 1, 0, ksize=min(k, 31))
        sobely = cv2.Sobel(img_gray, cv2.CV_64F, 0, 1, ksize=min(k, 31))
        sobel_comb = cv2.magnitude(sobelx, sobely)
        sobel_8u = cv2.convertScaleAbs(sobel_comb)
        return cv2.cvtColor(sobel_8u, cv2.COLOR_GRAY2BGR)

    elif filtro == "Substract":
        k_sub = max(3, k)
        suave = cv2.GaussianBlur(img, (k_sub, k_sub), 0)
        diff = cv2.absdiff(img, suave)
        # Escalado con factor para hacer los bordes y texturas claramente apreciables
        sub_visible = cv2.convertScaleAbs(diff, alpha=4.0)
        return sub_visible

    elif filtro == "Binary":
        _, bin_img = cv2.threshold(img_gray, 128, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        return cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)

    return img.copy()


def aplicar_morfologia_binaria(img, umbral: int = 128, k_size: int = 3, iter_erode: int = 0, iter_dilate: int = 0):
    """
    Módulo de Morfología y Binarización.
    """
    img_gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if len(img.shape) == 3 else img

    # Binarización con umbral dinámico
    _, bin_img = cv2.threshold(img_gray, umbral, 255, cv2.THRESH_BINARY)

    # Tamaño de kernel de morfología impar
    k = max(1, k_size if k_size % 2 != 0 else k_size + 1)
    kernel = np.ones((k, k), np.uint8)
    resultado = bin_img.copy()

    if iter_erode > 0:
        resultado = cv2.erode(resultado, kernel, iterations=iter_erode)

    if iter_dilate > 0:
        resultado = cv2.dilate(resultado, kernel, iterations=iter_dilate)

    return resultado


def ejecutar_algoritmo(img_proc, algoritmo: str):
    """
    Ejecuta el algoritmo seleccionado directamente en la imagen resultante
    """
    if len(img_proc.shape) == 2:
        img_salida = cv2.cvtColor(img_proc, cv2.COLOR_GRAY2BGR)
        gray_proc = img_proc.copy()
    else:
        img_salida = img_proc.copy()
        gray_proc = cv2.cvtColor(img_proc, cv2.COLOR_BGR2GRAY)

    resultado_texto = ""

    if algoritmo == "Blobs":
        _, bin_local = cv2.threshold(gray_proc, 127, 255, cv2.THRESH_BINARY)
        num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(bin_local)
        
        num_blobs = max(0, num_labels - 1)
        resultado_texto = f"Blobs detectados: {num_blobs}"

        for i in range(1, num_labels):
            cx, cy = int(centroids[i][0]), int(centroids[i][1])
            cv2.circle(img_salida, (cx, cy), 5, (0, 0, 255), -1)

        cv2.putText(img_salida, resultado_texto, (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)

    elif algoritmo == "Bordes":
        _, bin_local = cv2.threshold(gray_proc, 127, 255, cv2.THRESH_BINARY)
        contornos, _ = cv2.findContours(bin_local, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        num_bordes = len(contornos)
        resultado_texto = f"Bordes/Contornos: {num_bordes}"

        cv2.drawContours(img_salida, contornos, -1, (0, 255, 0), 2)
        cv2.putText(img_salida, resultado_texto, (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 0), 2)

    elif algoritmo == "OCR":
        try:
            reader = get_ocr_reader()
            results = reader.readtext(gray_proc)
            textos = [res[1] for res in results if res[1].strip()]
            resultado_texto = " | ".join(textos) if textos else "No se detectó texto"

            for bbox, text, prob in results:
                pts = np.array(bbox, np.int32).reshape((-1, 1, 2))
                cv2.polylines(img_salida, [pts], True, (255, 0, 0), 2)
                cv2.putText(img_salida, text, (int(bbox[0][0]), int(bbox[0][1]) - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)
        except Exception as ex:
            resultado_texto = f"OCR Error: {ex}"

    elif algoritmo == "QR":
        qr_detector = cv2.QRCodeDetector()
        ret_qr, decode_info, puntos, _ = qr_detector.detectAndDecodeMulti(img_salida)

        textos_qr = []
        if ret_qr and puntos is not None:
            for info, pts in zip(decode_info, puntos):
                if info:
                    textos_qr.append(info)
                    pts = pts.astype(int)
                    cv2.polylines(img_salida, [pts], True, (0, 255, 0), 3)
                    cv2.putText(img_salida, info[:25], (pts[0][0], pts[0][1] - 10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

        resultado_texto = " | ".join(textos_qr) if textos_qr else "No se detectó código QR"

    return img_salida, resultado_texto
