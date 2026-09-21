# -*- coding: utf-8 -*-
"""
test_video.py
--------------
Script de uso personal, no forma parte del informe. Muestra lado a lado, sobre
el video real de Ferrogas, la diferencia entre el modelo YOLOv8n base (COCO)
y el modelo YOLOv8n reentrenado especificamente con el dataset de Ferrogas.
"""

# os: para construir rutas de archivos.
# time: para medir el tiempo entre cuadros y calcular los FPS.
import os
import time

# cv2 (OpenCV): lectura del video y manejo de la ventana.
# numpy: se usa puntualmente para pegar las dos imagenes lado a lado.
# YOLO (Ultralytics): carga y ejecuta cada una de las dos redes a comparar.
import cv2
import numpy as np
from ultralytics import YOLO

# Carpeta de este script, y a partir de ella, la carpeta del otro proyecto
# ("Validacion real 2.2") donde estan el video real y el modelo entrenado con
# el dataset de Ferrogas, que es lo que aca se compara contra el modelo base.
BASE = os.path.dirname(os.path.abspath(__file__))
CARPETA_2_2 = os.path.join(BASE, "..", "..", "Validacion real 2.2")

RUTA_VIDEO = os.path.join(CARPETA_2_2, "dataset", "raw", "WIN_20260810_14_33_26_Pro.mp4")
RUTA_MODELO_FERROGAS = os.path.join(
    CARPETA_2_2, "resultados", "runs", "detect", "ferrogas_model", "weights", "best.pt"
)


def main():
    print("Cargando modelo base (COCO)...")
    # Se busca primero el archivo local de pesos base; si no esta
    # descargado, se le pasa a YOLO el nombre "yolov8n.pt" a secas y la
    # propia libreria lo descarga.
    ruta_base = os.path.join(BASE, "..", "modelos_base", "yolov8n.pt")
    if os.path.exists(ruta_base):
        modelo_base = YOLO(ruta_base)
    else:
        modelo_base = YOLO("yolov8n.pt")

    if not os.path.exists(RUTA_MODELO_FERROGAS):
        # Sin el modelo reentrenado no hay nada que comparar contra el
        # modelo base, asi que se corta la ejecucion con un aviso claro.
        print("Error: no se encontro el modelo reentrenado con Ferrogas en:")
        print(" ", RUTA_MODELO_FERROGAS)
        print("Hace falta correr antes entrenar_ferrogas.py")
        return

    print("Cargando modelo reentrenado con Ferrogas...")
    modelo_ferrogas = YOLO(RUTA_MODELO_FERROGAS)

    if not os.path.exists(RUTA_VIDEO):
        print("Error: no se encontro el video en:", RUTA_VIDEO)
        return

    # A diferencia de test_webcam.py, aca VideoCapture recibe la ruta de un
    # archivo de video en lugar del indice de una camara.
    captura = cv2.VideoCapture(RUTA_VIDEO)
    if not captura.isOpened():
        print("Error: no se pudo abrir el video")
        return

    print("Video cargado. Presionar 'q' o ESC para salir.")

    tiempo_anterior = 0

    # Se recorre el video cuadro por cuadro. A diferencia de test_webcam.py,
    # aca cada cuadro se procesa dos veces, una con cada modelo, para poder
    # mostrar la comparacion lado a lado.
    while True:
        se_pudo_leer, cuadro = captura.read()
        if not se_pudo_leer:
            # read() devuelve False cuando ya no quedan mas cuadros, que es
            # como OpenCV avisa que el video termino.
            print("Fin del video")
            break

        # Se corre el mismo cuadro por los dos modelos por separado, y a cada
        # resultado se le pide directamente el cuadro ya dibujado con sus
        # cajas (plot()).
        resultado_base = modelo_base(cuadro, conf=0.3, verbose=False)[0].plot()
        resultado_ferrogas = modelo_ferrogas(cuadro, conf=0.3, verbose=False)[0].plot()

        # Los FPS que se calculan aca reflejan el costo de correr AMBOS
        # modelos sobre el mismo cuadro, no solo uno, por eso el numero va a
        # ser mas bajo que si se mostrara un unico modelo a la vez.
        tiempo_actual = time.time()
        diferencia = tiempo_actual - tiempo_anterior
        if diferencia > 0:
            fps = 1 / diferencia
        else:
            fps = 0
        tiempo_anterior = tiempo_actual

        cv2.putText(resultado_base, "1. ANTES: YOLOv8 Base (COCO)", (15, 35),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        cv2.putText(resultado_base, "FPS: %.1f" % fps, (15, 65),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

        cv2.putText(resultado_ferrogas, "2. DESPUES: YOLOv8 Reentrenado (Ferrogas)", (15, 35),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.putText(resultado_ferrogas, "FPS: %.1f" % fps, (15, 65),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

        # np.hstack pega las dos imagenes una al lado de la otra en
        # horizontal (mismo alto, ancho sumado), armando el cuadro
        # comparativo que se muestra en una sola ventana.
        combinado = np.hstack((resultado_base, resultado_ferrogas))
        cv2.imshow("Test Video", combinado)

        # Se sale con "q" o con la tecla ESC (codigo 27).
        tecla = cv2.waitKey(1) & 0xFF
        if tecla == ord('q') or tecla == 27:
            break

    # Al terminar (fin del video o tecla de salida) se libera el archivo de
    # video y se cierran las ventanas abiertas.
    captura.release()
    cv2.destroyAllWindows()
    print("Programa finalizado.")


if __name__ == "__main__":
    main()
