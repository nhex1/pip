# -*- coding: utf-8 -*-
"""
modelos.py
----------
Punto de entrada unico del proyecto para todo lo relacionado con las redes
de la comparativa: que redes existen, como se entrenan, como se vuelven a
cargar ya entrenadas y como se las hace predecir.

Este archivo no sabe entrenar ni predecir por si mismo. Su unico trabajo es
mirar el diccionario MODELOS, fijarse de que libreria viene la red pedida, y
llamar a la funcion correspondiente en uno de estos dos archivos:

  - modelos_ultralytics.py: todo lo que hace falta para la familia YOLO
    (yolov5, yolov8, yolov9, yolov10, yolo11, yolo12).
  - modelos_torchvision.py: todo lo que hace falta para SSD y Faster R-CNN,
    incluida la lectura del dataset y el ciclo de entrenamiento escrito a
    mano, porque Torchvision no trae nada de eso incorporado.

El resto de los scripts del proyecto (entrenamiento_modelos.py, metricas.py,
etc.) solo conocen a este archivo: piden "entrenar la red X" o "predecir con
la red X" y no necesitan saber de que libreria salio esa red.

Para agregar una red nueva a la comparativa alcanza con sumar una entrada al
diccionario MODELOS.
"""

# modelos_ultralytics y modelos_torchvision: los dos archivos que saben, cada
# uno, como entrenar, cargar y predecir con las redes de su propia libreria.
import modelos_ultralytics
import modelos_torchvision

# Estas cuatro funciones se escribieron en modelos_torchvision.py porque son
# las que arman el dataset en el formato que esa libreria necesita. Se las
# vuelve a exponer aca para que el resto de los scripts pueda seguir
# llamandolas como modelos.leer_etiqueta_yolo(...), modelos.listar_imagenes(...),
# etc., sin enterarse de que en realidad viven en otro archivo.
leer_etiqueta_yolo = modelos_torchvision.leer_etiqueta_yolo
listar_imagenes = modelos_torchvision.listar_imagenes
ruta_etiqueta_de_imagen = modelos_torchvision.ruta_etiqueta_de_imagen
cargar_imagen_como_tensor = modelos_torchvision.cargar_imagen_como_tensor


# Nombres de las clases, en el mismo orden que el numero de clase que
# aparece en los archivos de etiquetas.
# Clases del conjunto de Ferrogas, en el mismo orden que el numero de clase
# que aparece en los archivos de etiquetas. Cambiar el orden invalida
# todas las etiquetas ya escritas.
LISTA_DE_CLASES = ["Auto", "Colectivo", "Moto", "Ambulancia"]


# ======================================================================
# DECLARACION DE LAS REDES A COMPARAR
# ======================================================================
# "libreria" indica de donde sale cada red y, por lo tanto, a que archivo hay
# que llamar para entrenarla. "peso" es el archivo de pesos pre-entrenados
# (Ultralytics) o el nombre del constructor (Torchvision).

MODELOS = {
    # Familia YOLO (Ultralytics): a cada una le alcanza con indicar el
    # nombre del archivo de pesos pre-entrenados en COCO. Todas se entrenan
    # de la misma forma generica, resuelta en modelos_ultralytics.py.
    "yolov5nu": {"libreria": "ultralytics", "peso": "yolov5nu.pt"},
    "yolov8n": {"libreria": "ultralytics", "peso": "yolov8n.pt"},
    # Variante recortada de YOLOv8n: la misma red sin el nivel P5, segun la
    # modificacion que propone el apartado 2.2.4. "arquitectura" apunta al
    # YAML que la describe; los pesos de COCO se cargan igual, y de ellos se
    # transfiere lo que coincide, que es todo el backbone hasta P4.
    "yolov8n_recortada": {"libreria": "ultralytics", "peso": "yolov8n.pt",
                          "arquitectura": "yolov8n-p34.yaml"},
    "yolov9t": {"libreria": "ultralytics", "peso": "yolov9t.pt"},
    "yolov10n": {"libreria": "ultralytics", "peso": "yolov10n.pt"},
    "yolo11n": {"libreria": "ultralytics", "peso": "yolo11n.pt"},
    "yolo12n": {"libreria": "ultralytics", "peso": "yolo12n.pt"},
    # Redes de Torchvision: "peso" aca no es un archivo sino el nombre de la
    # funcion constructora dentro de torchvision.models.detection (ver
    # crear_modelo_torchvision en modelos_torchvision.py). Se entrenan con el
    # ciclo manual escrito en ese mismo archivo.
    "faster_rcnn_resnet50": {"libreria": "torchvision", "peso": "fasterrcnn_resnet50_fpn"},
    "faster_rcnn_mobilenet": {"libreria": "torchvision", "peso": "fasterrcnn_mobilenet_v3_large_fpn"},
    # SSD300 con backbone VGG16 diverge con la tasa de aprendizaje general: la
    # pérdida se vuelve no representable alrededor de la sexta epoca. El paper
    # original de SSD emplea 1e-3 con lotes de 32, lo que escalado al lote de 8
    # usado aca equivale aproximadamente a 2.5e-4. Se le asigna entonces una
    # tasa propia, mas baja que la del resto.
    "ssd300_vgg16": {"libreria": "torchvision", "peso": "ssd300_vgg16", "tasa_aprendizaje": 0.0005},
    "ssdlite_mobilenet": {"libreria": "torchvision", "peso": "ssdlite320_mobilenet_v3_large"},
}


def listar_modelos():
    """Devuelve los nombres de todas las redes declaradas."""
    nombres = []
    # Recorrer un diccionario con "for" entrega sus claves, que en este caso
    # son justamente los nombres de las redes (por ejemplo "yolov8n").
    for nombre in MODELOS:
        nombres.append(nombre)
    return nombres


def obtener_libreria(nombre):
    """Indica de que libreria proviene una red."""
    # Se busca la entrada de esa red dentro del diccionario MODELOS y se
    # devuelve su clave "libreria" ("ultralytics" o "torchvision").
    return MODELOS[nombre]["libreria"]


def leer_historial(carpeta_salida, nombre):
    """
    Devuelve la evolucion epoca por epoca de una red ya entrenada.

    Solo tiene sentido para Ultralytics, que deja esa evolucion escrita en un
    results.csv al entrenar. Para Torchvision el historial lo arma quien
    llama a entrenar(), con el gancho al_terminar_epoca, porque ahi el ciclo
    esta escrito a mano y no queda ningun archivo equivalente.
    """
    if MODELOS[nombre]["libreria"] == "ultralytics":
        return modelos_ultralytics.leer_historial(carpeta_salida, nombre)
    return []


def contar_parametros(modelo):
    """Cuenta los parametros entrenables de una red."""
    total = 0
    # modelo.parameters() devuelve todos los tensores de pesos de la red
    # (uno por cada capa). numel() ("number of elements") cuenta cuantos
    # numeros individuales tiene cada tensor, sin importar su forma. La suma
    # de todos esos numeros es la cantidad total de parametros de la red,
    # que es una medida habitual de cuan "grande" o "pesada" es una
    # arquitectura.
    for parametro in modelo.parameters():
        total = total + parametro.numel()
    return total


# ======================================================================
# DESPACHO A CADA LIBRERIA
# ======================================================================
# Estas tres funciones son el unico contacto que el resto del proyecto tiene
# con las redes. Cada una mira la libreria declarada en MODELOS y llama a la
# funcion equivalente en modelos_ultralytics.py o en modelos_torchvision.py.
# Torchvision ademas necesita saber cuantas clases tiene que predecir la
# cabeza de la red (las de la maqueta mas una para el fondo), por eso se le
# pasa esa cantidad como parametro en lugar de que ese archivo tenga que
# calcularla por su cuenta.

def entrenar(nombre, carpeta_salida, epocas, tamano_imagen, tamano_lote,
             al_terminar_epoca=None):
    """
    Entrena la red indicada y devuelve la ruta del archivo de pesos obtenido.
    Es el unico punto de entrada que necesita conocer el resto del proyecto.
    """
    configuracion = MODELOS[nombre]

    if configuracion["libreria"] == "ultralytics":
        return modelos_ultralytics.entrenar(
            nombre, configuracion, carpeta_salida, epocas, tamano_imagen, tamano_lote
        )

    cantidad_de_clases = len(LISTA_DE_CLASES) + 1
    return modelos_torchvision.entrenar(
        nombre, configuracion, carpeta_salida, epocas, tamano_lote, cantidad_de_clases,
        al_terminar_epoca
    )


def cargar_entrenado(nombre, ruta_pesos):
    """Vuelve a cargar una red ya entrenada, lista para predecir."""
    configuracion = MODELOS[nombre]

    if configuracion["libreria"] == "ultralytics":
        return modelos_ultralytics.cargar_entrenado(ruta_pesos)

    cantidad_de_clases = len(LISTA_DE_CLASES) + 1
    return modelos_torchvision.cargar_entrenado(configuracion, ruta_pesos, cantidad_de_clases)


def predecir(nombre, modelo, ruta_imagen):
    """
    Corre la red sobre una imagen y devuelve siempre el mismo formato, sin
    importar de que libreria venga: las cajas en pixeles por esquinas, la
    confianza de cada deteccion, y la clase empezando en cero.

    Esta funcion es la que le permite a metricas.py medir a cualquier red de
    la misma manera: sin importar que libreria la entreno, quien llama a
    predecir() siempre recibe exactamente las mismas tres listas.
    """
    configuracion = MODELOS[nombre]

    if configuracion["libreria"] == "ultralytics":
        return modelos_ultralytics.predecir(modelo, ruta_imagen)

    return modelos_torchvision.predecir(modelo, ruta_imagen)
