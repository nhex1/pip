# -*- coding: utf-8 -*-
"""
test_webcam.py
---------------
Script de uso personal, no forma parte del informe. Muestra en vivo, por
camara web, las detecciones del modelo YOLOv8n reentrenado con el dataset de
la maqueta.
"""

# os: para construir rutas de archivos.
# time: para medir el tiempo entre cuadros y calcular los FPS en vivo.
import os
import time

# cv2 (OpenCV): manejo de la camara y de la ventana de video.
# YOLO (Ultralytics): carga y ejecuta la red de deteccion.
import cv2
from ultralytics import YOLO

# Carpeta donde esta guardado este mismo script, usada como referencia para
# construir las rutas a los modelos.
BASE = os.path.dirname(os.path.abspath(__file__))


def main():
    # Se usa el yolov8n reentrenado con la maqueta si existe, o el modelo
    # base de COCO como respaldo
    ruta_modelo_reentrenado = os.path.join(BASE, "..", "resultados", "yolov8n", "weights", "best.pt")

    if os.path.exists(ruta_modelo_reentrenado):
        print("Cargando modelo reentrenado con la maqueta:", ruta_modelo_reentrenado)
        modelo = YOLO(ruta_modelo_reentrenado)
        # El modelo reentrenado ya tiene solo 3 clases propias (ambulancia,
        # auto, camion), asi que no hace falta filtrar: se muestran todas.
        clases_a_mostrar = None
    else:
        print("No se encontro el modelo reentrenado, se usa el modelo base de COCO")
        modelo = YOLO(os.path.join(BASE, "..", "modelos_base", "yolov8n.pt"))
        # El modelo base de COCO reconoce 80 clases distintas (personas,
        # animales, objetos, etc.). Se filtra para mostrar solo los numeros
        # de clase de COCO que corresponden a vehiculos: 2 = auto, 3 = moto,
        # 5 = colectivo/bus, 7 = camion.
        clases_a_mostrar = [2, 3, 5, 7]  # clases de vehiculos en COCO

    # Nota: si la webcam integrada de la notebook es el indice 0, la camara
    # USB suele ser el indice 1, o viceversa
    indice_camara = 1
    # VideoCapture abre la camara indicada por su indice (un numero que el
    # sistema operativo asigna a cada dispositivo de video conectado).
    captura = cv2.VideoCapture(indice_camara)

    if not captura.isOpened():
        # isOpened() devuelve False si el indice no corresponde a ninguna
        # camara disponible, por ejemplo si esta ocupada por otro programa o
        # si el numero de indice no es el correcto.
        print("Error: no se pudo abrir la camara en el indice", indice_camara)
        print("Se puede probar cambiando indice_camara a 0 o 2 en el codigo")
        return

    print("Camara iniciada. Presionar 'q' en la ventana de video para salir.")

    tiempo_anterior = 0

    # Bucle de video: se repite una vez por cada cuadro (frame) que entrega
    # la camara, hasta que el usuario presiona "q" o falla la lectura.
    while True:
        se_pudo_leer, cuadro = captura.read()
        if not se_pudo_leer:
            print("Error al recibir el cuadro de la camara")
            break

        # Se corre la red sobre el cuadro actual. "classes" filtra que
        # numeros de clase se quieren mostrar (None significa que se
        # muestran todas: las 3 propias de la maqueta). "conf" es el umbral
        # de confianza minimo para dibujar una deteccion en pantalla; a
        # diferencia de metricas.py, aca no interesa ver las detecciones poco
        # confiables, sino mostrar solo las que se ven razonablemente bien.
        resultados = modelo(cuadro, classes=clases_a_mostrar, conf=0.4, verbose=False)
        # plot() devuelve una copia del cuadro con las cajas, clases y
        # confianzas ya dibujadas encima, lista para mostrar.
        cuadro_anotado = resultados[0].plot()

        # resultados[0].boxes es la lista de detecciones del cuadro actual;
        # puede venir vacia (pero no None) si no hubo ninguna deteccion, por
        # eso la comprobacion contra None es solo una proteccion adicional.
        cajas = resultados[0].boxes
        if cajas is not None:
            cantidad_de_vehiculos = len(cajas)
        else:
            cantidad_de_vehiculos = 0

        # Los FPS en vivo se calculan con el tiempo real transcurrido entre
        # un cuadro y el siguiente (a diferencia de metricas.py, que mide
        # solo el tiempo de inferencia): aca importa el rendimiento que
        # percibe el usuario, que tambien incluye el tiempo de leer la
        # camara y dibujar en pantalla.
        tiempo_actual = time.time()
        diferencia = tiempo_actual - tiempo_anterior
        if diferencia > 0:
            fps = 1 / diferencia
        else:
            fps = 0
        tiempo_anterior = tiempo_actual

        cv2.putText(cuadro_anotado, "Vehiculos detectados: " + str(cantidad_de_vehiculos), (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        cv2.putText(cuadro_anotado, "FPS: %.1f" % fps, (20, 80),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)

        cv2.imshow("Test Webcam", cuadro_anotado)

        # waitKey(1) espera 1 milisegundo por una tecla y deja que la ventana
        # se refresque; el "& 0xFF" es necesario en algunos sistemas
        # operativos para leer correctamente el codigo de la tecla.
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    # Al salir del bucle se libera la camara (para que otros programas
    # puedan volver a usarla) y se cierran las ventanas de video abiertas.
    captura.release()
    cv2.destroyAllWindows()
    print("Programa finalizado.")


if __name__ == "__main__":
    main()
