# -*- coding: utf-8 -*-
"""
modelos_ultralytics.py
-----------------------
Todo lo que hace falta para entrenar, cargar y hacer predecir a la familia
YOLO (yolov5, yolov8, yolov9, yolov10, yolo11, yolo12), que en este proyecto
viene de la libreria Ultralytics.

Ultralytics trae un metodo de entrenamiento propio (YOLO.train) que resuelve
por dentro todo el ciclo: leer el dataset, calcular la perdida, actualizar
los pesos y guardar los mejores. Por eso este archivo es corto: para cada
operacion alcanza con un llamado a la libreria.

Ninguna funcion de aca se usa directamente desde otro script del proyecto:
modelos.py es quien decide cuando llamarlas, mirando la libreria declarada
para cada red en su diccionario MODELOS.
"""

# os: para construir la ruta a los pesos pre-entrenados y al dataset.
import os

# torch: hace falta puntualmente para convertir las clases predichas al tipo
# de numero entero que el resto del proyecto espera (ver predecir, mas abajo).
import torch

# YOLO: la clase de Ultralytics que envuelve a toda la familia de redes YOLO.
from ultralytics import YOLO


# Carpeta de este script, y a partir de ella, la carpeta donde se guardan los
# pesos pre-entrenados descargados una sola vez ("modelos_base") y la carpeta
# del dataset ya preparado por preparacion_dataset.py.
CARPETA_SCRIPT = os.path.dirname(os.path.abspath(__file__))
CARPETA_MODELOS_BASE = os.path.join(CARPETA_SCRIPT, "..", "modelos_base")
CARPETA_DATASET = os.path.join(CARPETA_SCRIPT, "..", "dataset", "maqueta")


def entrenar(nombre, configuracion, carpeta_salida, epocas, tamano_imagen, tamano_lote):
    """Entrena una red de la familia YOLO usando el metodo propio de Ultralytics."""
    # Se busca primero el archivo de pesos pre-entrenados dentro de la
    # carpeta local "modelos_base" (para no depender de tener internet cada
    # vez que se entrena). Si no esta descargado ahi, se le pasa a YOLO
    # directamente el nombre del archivo (por ejemplo "yolov8n.pt") y la
    # propia libreria Ultralytics se encarga de descargarlo.
    ruta_pesos = os.path.join(CARPETA_MODELOS_BASE, configuracion["peso"])
    if not os.path.exists(ruta_pesos):
        ruta_pesos = configuracion["peso"]

    modelo = YOLO(ruta_pesos)
    # El metodo train() de Ultralytics resuelve todo el ciclo de
    # entrenamiento por dentro (recorrer el dataset, calcular la perdida,
    # actualizar los pesos, guardar los mejores) sin que este archivo tenga
    # que escribir ese ciclo a mano, a diferencia de lo que hace falta para
    # las redes de Torchvision en modelos_torchvision.py.
    #   - data: la ubicacion del data.yaml armado por preparacion_dataset.py.
    #   - epochs, imgsz, batch: las mismas condiciones de entrenamiento para
    #     todas las redes, definidas en entrenamiento_modelos.py.
    #   - project y name: donde va a guardar los resultados (pesos, graficos,
    #     etc.), organizados como carpeta_salida/nombre/.
    #   - exist_ok=True: permite volver a entrenar sobre una carpeta que ya
    #     existe de una corrida anterior, sin que Ultralytics la rechace.
    #   - plots=True: ademas de los pesos, genera los graficos de curvas de
    #     entrenamiento que Ultralytics sabe producir.
    modelo.train(
        data=os.path.join(CARPETA_DATASET, "data.yaml"),
        epochs=epocas,
        imgsz=tamano_imagen,
        batch=tamano_lote,
        project=carpeta_salida,
        name=nombre,
        exist_ok=True,
        verbose=False,
        plots=True,
    )

    # Ultralytics guarda automaticamente, ademas de los pesos de la ultima
    # epoca, una copia de los pesos de la epoca en la que el modelo midio
    # mejor durante el entrenamiento. Esos son los que interesa conservar.
    ruta_mejores_pesos = os.path.join(carpeta_salida, nombre, "weights", "best.pt")
    return ruta_mejores_pesos


def cargar_entrenado(ruta_pesos):
    """Vuelve a cargar una red YOLO ya entrenada, lista para predecir."""
    # Para Ultralytics alcanza con pasarle al constructor YOLO la ruta del
    # archivo de pesos: el objeto que devuelve ya sabe reconstruir la
    # arquitectura correcta a partir de lo guardado en ese archivo.
    return YOLO(ruta_pesos)


def predecir(modelo, ruta_imagen):
    """
    Corre una red YOLO sobre una imagen y devuelve las cajas, la confianza y
    la clase de cada deteccion, en el mismo formato que usa el resto del
    proyecto sin importar la libreria.
    """
    # Se pide un umbral de confianza muy bajo a proposito: el calculo de mAP
    # necesita ver tambien las detecciones poco confiables para poder
    # construir la curva completa. Si se dejara el valor por defecto de
    # Ultralytics (0.25), esta familia entregaria menos detecciones que las
    # de Torchvision y la comparacion quedaria falseada.
    # predict() devuelve una lista con un resultado por cada imagen de
    # entrada; como aca se le pasa una sola imagen, se toma el primero ([0]).
    resultado = modelo.predict(ruta_imagen, conf=0.001, verbose=False)[0]
    # xyxy son las cajas ya en el formato de esquinas (x1, y1, x2, y2). .cpu()
    # asegura que el tensor quede en memoria de procesador comun, sin
    # importar si la prediccion se corrio en GPU.
    cajas = resultado.boxes.xyxy.cpu()
    confianzas = resultado.boxes.conf.cpu()
    clases = resultado.boxes.cls.cpu().to(torch.int64)
    return cajas, confianzas, clases
