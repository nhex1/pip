# -*- coding: utf-8 -*-
"""
modelos_torchvision.py
------------------------
Todo lo que hace falta para entrenar, cargar y hacer predecir a las redes de
Torchvision de la comparativa (SSD y Faster R-CNN), incluido lo que
Ultralytics resuelve solo y Torchvision no trae incorporado:

  - Leer el dataset armado por preparacion_dataset.py y dejarlo en el formato
    que Torchvision espera (mas abajo, "LECTURA DEL DATASET").
  - Construir cada arquitectura con aprendizaje por transferencia, cambiando
    su cabeza de clasificacion para que prediga las clases de la maqueta en
    lugar de las 80 de COCO (mas abajo, "CREACION DE LAS REDES").
  - Escribir a mano el ciclo de entrenamiento: recorrer el dataset por lotes,
    calcular la perdida y actualizar los pesos (mas abajo, "ENTRENAMIENTO").

Ninguna funcion de entrenamiento o prediccion de aca se usa directamente
desde otro script del proyecto: modelos.py es quien decide cuando llamarlas,
mirando la libreria declarada para cada red en su diccionario MODELOS. Las
funciones de lectura del dataset (leer_etiqueta_yolo, listar_imagenes,
ruta_etiqueta_de_imagen, cargar_imagen_como_tensor) si las vuelve a usar
metricas.py, por eso modelos.py las expone de nuevo tal cual salen de aca.
"""

# os: rutas de archivos y carpetas.
import os

# cv2 (OpenCV): lectura de imagenes desde el disco.
# torch: la libreria base de PyTorch, con los tensores y las herramientas de
# entrenamiento (optimizadores, calculo de gradientes, etc.).
# torchvision: trae las arquitecturas de deteccion SSD y Faster R-CNN, ya
# pre-entrenadas sobre el dataset COCO.
import cv2
import torch
import torchvision

# Estas tres clases y este modulo importan las piezas especificas de
# Torchvision que hacen falta para reemplazar la cabeza de clasificacion de
# cada arquitectura (ver crear_modelo_torchvision, mas abajo).
from torchvision.models.detection.faster_rcnn import FastRCNNPredictor
from torchvision.models.detection.ssd import SSDClassificationHead
from torchvision.models.detection.ssdlite import SSDLiteClassificationHead
from torchvision.models.detection import _utils as utilidades_deteccion


# Carpeta de este script, y a partir de ella, la carpeta del dataset ya
# preparado por preparacion_dataset.py.
CARPETA_SCRIPT = os.path.dirname(os.path.abspath(__file__))
CARPETA_DATASET = os.path.join(CARPETA_SCRIPT, "..", "dataset", "ferrogas")

# Tasa de aprendizaje que se usa cuando una red no declara una propia en
# modelos.py, y limite al que se recortan los gradientes antes de actualizar
# los pesos, para que una actualizacion desmedida no desestabilice el
# entrenamiento. Ninguna de las dos hace falta del lado de Ultralytics,
# porque YOLO.train() ya trae sus propios valores por defecto.
TASA_DE_APRENDIZAJE_GENERAL = 0.005
LIMITE_DE_GRADIENTE = 10.0


# ======================================================================
# LECTURA DEL DATASET
# ======================================================================

def leer_etiqueta_yolo(ruta_etiqueta, ancho_imagen, alto_imagen):
    """
    Lee un archivo de etiquetas en formato YOLO (clase y caja normalizada por
    centro, ancho y alto) y lo devuelve en el formato que espera Torchvision
    (caja en pixeles por esquinas, y clase corrida en uno porque el cero
    esta reservado para el fondo).
    """
    cajas = []
    clases = []

    if not os.path.exists(ruta_etiqueta):
        # Una imagen sin archivo de etiquetas se interpreta como una imagen
        # sin objetos: se le devuelven listas vacias en lugar de fallar.
        return cajas, clases

    archivo = open(ruta_etiqueta, "r", encoding="utf-8")
    lineas = archivo.readlines()
    archivo.close()

    # Cada linea del archivo describe un objeto anotado, con 5 numeros:
    # clase, centro_x, centro_y, ancho y alto. Los cuatro ultimos estan
    # normalizados (van de 0 a 1) porque son una fraccion del tamano de la
    # imagen, sin importar su resolucion real. Torchvision, en cambio,
    # trabaja con coordenadas en pixeles, por eso hay que multiplicar cada
    # valor por el ancho o el alto reales de la imagen.
    for linea in lineas:
        partes = linea.strip().split()
        if len(partes) < 5:
            continue

        clase = int(float(partes[0]))
        centro_x = float(partes[1]) * ancho_imagen
        centro_y = float(partes[2]) * alto_imagen
        ancho = float(partes[3]) * ancho_imagen
        alto = float(partes[4]) * alto_imagen

        # YOLO describe la caja por su centro y su tamano; Torchvision la
        # describe por las coordenadas de la esquina superior izquierda
        # (x1, y1) y la esquina inferior derecha (x2, y2). Esta es esa
        # conversion.
        x1 = centro_x - ancho / 2.0
        y1 = centro_y - alto / 2.0
        x2 = centro_x + ancho / 2.0
        y2 = centro_y + alto / 2.0

        # Se descartan cajas degeneradas, que harian fallar el entrenamiento
        if x2 <= x1 or y2 <= y1:
            continue

        cajas.append([x1, y1, x2, y2])
        # Torchvision reserva la clase 0 para "fondo" (la ausencia de
        # objeto), asi que las clases reales del dataset se corren en uno:
        # la clase 0 del archivo (ambulancia) pasa a ser la clase 1 para
        # Torchvision, y asi sucesivamente.
        clases.append(clase + 1)

    return cajas, clases


def listar_imagenes(nombre_particion):
    """Devuelve las rutas de las imagenes de una particion del dataset."""
    # nombre_particion es "80% entrenamiento" o "20% validacion": los mismos
    # nombres de carpeta que escribio preparacion_dataset.py.
    carpeta = os.path.join(CARPETA_DATASET, "images", nombre_particion)
    rutas = []
    # sorted() garantiza que las imagenes siempre se recorran en el mismo
    # orden entre distintas ejecuciones, sin depender de como las devuelva el
    # sistema operativo.
    for nombre_archivo in sorted(os.listdir(carpeta)):
        if nombre_archivo.endswith(".jpg"):
            rutas.append(os.path.join(carpeta, nombre_archivo))
    return rutas


def ruta_etiqueta_de_imagen(ruta_imagen):
    """Dada la ruta de una imagen, devuelve la ruta de su archivo de etiquetas."""
    # A partir de una ruta como ".../images/80% entrenamiento/foto_001.jpg"
    # se reconstruye la ruta equivalente dentro de "labels", cambiando la
    # carpeta "images" por "labels" y la extension ".jpg" por ".txt", pero
    # conservando el mismo nombre de particion y de archivo.
    carpeta_imagen = os.path.dirname(ruta_imagen)
    nombre_particion = os.path.basename(carpeta_imagen)
    nombre_archivo = os.path.basename(ruta_imagen)
    nombre_sin_extension = nombre_archivo[:-4]
    return os.path.join(CARPETA_DATASET, "labels", nombre_particion, nombre_sin_extension + ".txt")


def cargar_imagen_como_tensor(ruta_imagen):
    """Lee una imagen del disco y la deja en el formato que espera Torchvision."""
    # OpenCV lee las imagenes con los canales de color en orden BGR (azul,
    # verde, rojo), pero las redes neuronales de Torchvision fueron
    # entrenadas esperando el orden habitual RGB, por eso se hace la
    # conversion.
    imagen = cv2.imread(ruta_imagen)
    imagen = cv2.cvtColor(imagen, cv2.COLOR_BGR2RGB)

    # cv2 entrega la imagen como una matriz con forma (alto, ancho, canales).
    # PyTorch espera los canales primero: (canales, alto, ancho). permute
    # reordena los ejes sin mover los datos en memoria mas de lo necesario.
    tensor = torch.from_numpy(imagen)
    tensor = tensor.permute(2, 0, 1)

    # Los valores de los pixeles vienen como enteros de 0 a 255. Se los pasa
    # a numeros de punto flotante entre 0.0 y 1.0, que es la escala con la
    # que trabajan las redes de Torchvision.
    tensor = tensor.float() / 255.0
    return tensor


class DatasetMaqueta(torch.utils.data.Dataset):
    """
    Entrega las imagenes y sus cajas en el formato que pide Torchvision.

    Un torch.utils.data.Dataset es la interfaz que PyTorch exige para poder
    recorrer datos de a lotes durante el entrenamiento: solo hace falta
    implementar __len__ (cuantos elementos hay en total) y __getitem__ (como
    se obtiene el elemento numero "indice"). El resto (mezclar, dividir en
    lotes, etc.) lo resuelve despues el DataLoader que se arma en entrenar().
    """

    def __init__(self, nombre_particion):
        # Al crear el dataset se guarda de una vez la lista de rutas de
        # imagenes de la particion pedida (entrenamiento o validacion). Las
        # imagenes en si no se cargan aca, sino recien en __getitem__, para
        # no tener todo el dataset en memoria al mismo tiempo.
        self.rutas = listar_imagenes(nombre_particion)

    def __len__(self):
        return len(self.rutas)

    def __getitem__(self, indice):
        # PyTorch llama a este metodo cada vez que necesita el elemento
        # numero "indice" del dataset, por ejemplo al armar un lote.
        ruta_imagen = self.rutas[indice]
        tensor = cargar_imagen_como_tensor(ruta_imagen)

        alto_imagen = tensor.shape[1]
        ancho_imagen = tensor.shape[2]

        ruta_etiqueta = ruta_etiqueta_de_imagen(ruta_imagen)
        cajas, clases = leer_etiqueta_yolo(ruta_etiqueta, ancho_imagen, alto_imagen)

        # Torchvision espera que el "objetivo" (target) de cada imagen sea un
        # diccionario con, como minimo, las claves "boxes" y "labels".
        objetivo = {}
        objetivo["boxes"] = torch.tensor(cajas, dtype=torch.float32).reshape(-1, 4)
        objetivo["labels"] = torch.tensor(clases, dtype=torch.int64)

        return tensor, objetivo


def agrupar_lote(lote):
    """
    Los modelos de Torchvision reciben listas de imagenes de distinto tamano,
    no un tensor unico, asi que el lote se arma simplemente separando en dos
    listas paralelas.

    Normalmente, para armar un lote, PyTorch apila las muestras en un unico
    tensor con una dimension extra. Eso solo funciona si todas las imagenes
    del lote tienen exactamente el mismo tamano, cosa que aca no se puede
    garantizar. Por eso se le indica al DataLoader (con el parametro
    collate_fn) que use esta funcion en lugar de la logica por defecto: en
    vez de apilar, simplemente separa las tuplas (imagen, objetivo) del lote
    en dos listas paralelas, que es el formato que las redes de deteccion de
    Torchvision aceptan directamente.
    """
    imagenes = []
    objetivos = []
    for imagen, objetivo in lote:
        imagenes.append(imagen)
        objetivos.append(objetivo)
    return imagenes, objetivos


# ======================================================================
# CREACION DE LAS REDES
# ======================================================================

def crear_capa_normalizacion(cantidad_canales):
    """
    Capa de normalizacion que necesita la cabeza de clasificacion de SSDlite.

    BatchNorm2d reescala internamente los valores que pasan por la red para
    que mantengan una media y una varianza estables durante el
    entrenamiento, lo cual ayuda a que converja mas rapido y de forma mas
    estable. SSDLiteClassificationHead no trae esta capa incluida: exige que
    se le pase una funcion que sepa construirla con la cantidad de canales
    que corresponda en cada punto de la cabeza, y esta funcion es esa pieza.
    Los valores eps y momentum son los mismos con los que Torchvision arma
    esta misma capa en el resto de la arquitectura SSDlite.
    """
    return torch.nn.BatchNorm2d(cantidad_canales, eps=0.001, momentum=0.03)


def crear_modelo_torchvision(nombre_constructor, cantidad_de_clases):
    """
    Construye una red de Torchvision con sus pesos pre-entrenados en COCO y le
    reemplaza la cabeza de clasificacion para que prediga las clases de la
    maqueta en lugar de las 80 de COCO. Esto es el aprendizaje por
    transferencia: se conserva todo lo que la red ya aprendio a ver, y solo
    se vuelve a entrenar la parte que decide que clase es cada objeto.

    Una red de deteccion se separa en dos partes: el "backbone", que es la
    parte que extrae caracteristicas visuales de la imagen (bordes, formas,
    texturas), y la "cabeza" (head), que es la parte final que, a partir de
    esas caracteristicas, decide donde hay un objeto y de que clase es. El
    backbone tarda mucho en aprender a reconocer formas y ese conocimiento
    sirve para cualquier conjunto de clases, por eso se lo deja como viene de
    COCO. La cabeza, en cambio, tiene una salida por cada clase posible, asi
    que hay que reconstruirla con "cantidad_de_clases" salidas (las clases de
    la maqueta mas una de fondo) en lugar de las 80 de COCO.
    """
    # getattr busca dentro del modulo torchvision.models.detection la funcion
    # cuyo nombre coincide con "nombre_constructor" (por ejemplo
    # "fasterrcnn_resnet50_fpn"). Esto evita tener que escribir un if
    # distinto por cada arquitectura solo para poder invocarla.
    constructor = getattr(torchvision.models.detection, nombre_constructor)
    # weights="DEFAULT" descarga (o reusa si ya estan en cache) los pesos
    # pre-entrenados oficiales de esa arquitectura sobre el dataset COCO.
    modelo = constructor(weights="DEFAULT")

    if nombre_constructor.startswith("fasterrcnn"):
        # En Faster R-CNN la cabeza de clasificacion es "box_predictor". Se
        # toma la cantidad de entradas que ya tenia (que depende del
        # backbone) y se crea un predictor nuevo con esa misma cantidad de
        # entradas pero con las salidas ajustadas a las clases de la
        # maqueta.
        cantidad_entradas = modelo.roi_heads.box_predictor.cls_score.in_features
        modelo.roi_heads.box_predictor = FastRCNNPredictor(
            cantidad_entradas, cantidad_de_clases
        )
        return modelo

    if nombre_constructor == "ssd300_vgg16":
        # En las redes SSD la cabeza de clasificacion depende de cuantos
        # canales de salida tiene el backbone y de cuantas "anclas" (cajas de
        # referencia de distintos tamanos y proporciones) se generan en cada
        # posicion de la imagen. Esos dos valores se consultan a la propia
        # red antes de construir la cabeza nueva.
        canales = utilidades_deteccion.retrieve_out_channels(modelo.backbone, (300, 300))
        anclas = modelo.anchor_generator.num_anchors_per_location()
        modelo.head.classification_head = SSDClassificationHead(
            canales, anclas, cantidad_de_clases
        )
        return modelo

    if nombre_constructor == "ssdlite320_mobilenet_v3_large":
        # SSDLite es una version liviana de SSD pensada para dispositivos con
        # poca capacidad de calculo. Ademas de canales y anclas, su cabeza
        # necesita una funcion para crear las capas de normalizacion que usa
        # internamente (crear_capa_normalizacion, definida mas arriba).
        canales = utilidades_deteccion.retrieve_out_channels(modelo.backbone, (320, 320))
        anclas = modelo.anchor_generator.num_anchors_per_location()
        modelo.head.classification_head = SSDLiteClassificationHead(
            canales, anclas, cantidad_de_clases, crear_capa_normalizacion
        )
        return modelo

    raise ValueError("Constructor de Torchvision no contemplado: " + nombre_constructor)


# ======================================================================
# ENTRENAMIENTO
# ======================================================================

def entrenar(nombre, configuracion, carpeta_salida, epocas, tamano_lote,
             cantidad_de_clases, al_terminar_epoca=None):
    """
    Entrena una red de Torchvision escribiendo el ciclo a mano: se recorre el
    dataset por lotes, se calculan las perdidas que devuelve la propia red, y
    se actualizan los pesos.

    A diferencia de Ultralytics, Torchvision no trae un metodo "entrenar" que
    resuelva todo por dentro: solo da la red neuronal y hay que escribir el
    bucle de entrenamiento (el ciclo de epocas y lotes) a mano, con las
    herramientas generales de PyTorch.
    """
    modelo = crear_modelo_torchvision(configuracion["peso"], cantidad_de_clases)
    # modelo.train() pone la red en "modo entrenamiento": algunas capas (como
    # las de normalizacion) se comportan distinto durante el entrenamiento
    # que durante la prediccion, y ademas en este modo la red, al recibir
    # tambien los objetivos, devuelve las perdidas en lugar de predicciones.
    modelo.train()

    # El DataLoader es el objeto de PyTorch que recorre el DatasetMaqueta y
    # arma los lotes. shuffle=True mezcla el orden de las imagenes en cada
    # epoca, para que la red no aprenda un orden en particular. collate_fn
    # indica que hay que usar agrupar_lote en lugar del armado de lotes por
    # defecto, porque las imagenes tienen tamanos distintos entre si.
    datos = DatasetMaqueta("80% entrenamiento")
    cargador = torch.utils.data.DataLoader(
        datos,
        batch_size=tamano_lote,
        shuffle=True,
        collate_fn=agrupar_lote,
    )

    # Se junta la lista de parametros que realmente se van a entrenar. Todos
    # los parametros de estas redes tienen requires_grad en True salvo que se
    # los hubiera congelado a proposito, cosa que este proyecto no hace; el
    # filtro se deja de todos modos porque es la forma estandar y segura de
    # armar esta lista en PyTorch.
    parametros = []
    for parametro in modelo.parameters():
        if parametro.requires_grad:
            parametros.append(parametro)

    # Casi todas las redes usan la misma tasa de aprendizaje general, salvo
    # las que declaran una propia en el diccionario MODELOS de modelos.py
    # (como ssd300_vgg16, que necesita una mas baja para no divergir).
    if "tasa_aprendizaje" in configuracion:
        tasa_de_aprendizaje = configuracion["tasa_aprendizaje"]
    else:
        tasa_de_aprendizaje = TASA_DE_APRENDIZAJE_GENERAL

    # El optimizador es el algoritmo que, en base al gradiente calculado en
    # cada paso, decide cuanto y en que direccion mover cada peso de la red
    # para reducir la perdida. Se usa SGD (descenso por gradiente
    # estocastico) con momentum, que es el optimizador clasico con el que
    # fueron entrenadas originalmente estas arquitecturas.
    optimizador = torch.optim.SGD(
        parametros, lr=tasa_de_aprendizaje, momentum=0.9, weight_decay=0.0005
    )

    # Bucle principal de entrenamiento: se repite una vez por cada epoca
    # pedida, y en cada epoca se recorre el dataset completo, lote por lote.
    epoca = 0
    while epoca < epocas:
        suma_de_perdidas = 0.0
        cantidad_de_lotes = 0

        for imagenes, objetivos in cargador:
            # Cuando una red de deteccion de Torchvision esta en modo
            # entrenamiento y recibe tanto las imagenes como sus objetivos
            # reales, no devuelve una prediccion sino un diccionario con las
            # distintas perdidas internas que calcula (por ejemplo, el error
            # al ubicar la caja y el error al clasificar el objeto).
            perdidas = modelo(imagenes, objetivos)

            # La perdida total que se usa para entrenar es la suma de todas
            # esas perdidas parciales.
            perdida_total = 0
            for valor in perdidas.values():
                perdida_total = perdida_total + valor

            # Estos tres pasos son el ciclo estandar de PyTorch para
            # actualizar una red:
            #   1) zero_grad(): se borran los gradientes del paso anterior,
            #      porque por defecto PyTorch los va acumulando.
            #   2) backward(): se calcula, mediante retropropagacion, cuanto
            #      contribuyo cada peso de la red a la perdida obtenida.
            #   3) step(): el optimizador usa esos gradientes para corregir
            #      los pesos.
            optimizador.zero_grad()
            perdida_total.backward()
            # Se recortan los gradientes antes de actualizar, para que una
            # actualizacion desmedida no desestabilice el entrenamiento
            torch.nn.utils.clip_grad_norm_(parametros, LIMITE_DE_GRADIENTE)
            optimizador.step()

            suma_de_perdidas = suma_de_perdidas + float(perdida_total.detach())
            cantidad_de_lotes = cantidad_de_lotes + 1

        promedio = suma_de_perdidas / cantidad_de_lotes
        epoca = epoca + 1
        print("    epoca", epoca, "de", epocas, "- perdida promedio:", round(promedio, 4))

        # Gancho para medir la red al terminar cada epoca. Ultralytics deja
        # esa medicion escrita sola en su results.csv; aca, como el ciclo
        # esta escrito a mano, hay que pedirla explicitamente.
        #
        # La red se pasa a modo prediccion antes de medir y se vuelve a modo
        # entrenamiento despues. Si se midiera sin ese cambio, las capas de
        # normalizacion seguirian actualizando sus estadisticas con las
        # imagenes de validacion y el entrenamiento quedaria contaminado.
        if al_terminar_epoca is not None:
            modelo.eval()
            al_terminar_epoca(epoca, promedio, modelo)
            modelo.train()

    # A diferencia de Ultralytics, aca no existe un concepto de "mejor
    # epoca" guardado automaticamente: se entrenan todas las epocas pedidas
    # y se guardan los pesos obtenidos al final, con el mismo nombre de
    # archivo (best.pt) que usa Ultralytics, para que el resto del proyecto
    # pueda tratar a ambas librerias de la misma manera.
    carpeta_modelo = os.path.join(carpeta_salida, nombre, "weights")
    os.makedirs(carpeta_modelo, exist_ok=True)
    ruta_mejores_pesos = os.path.join(carpeta_modelo, "best.pt")
    torch.save(modelo.state_dict(), ruta_mejores_pesos)

    return ruta_mejores_pesos


# ======================================================================
# PREDICCION
# ======================================================================

def cargar_entrenado(configuracion, ruta_pesos, cantidad_de_clases):
    """Vuelve a cargar una red de Torchvision ya entrenada, lista para predecir."""
    # Para Torchvision hay que reconstruir primero la arquitectura vacia (con
    # la cabeza ya ajustada a la cantidad de clases correcta, igual que
    # durante el entrenamiento) y recien despues cargarle los pesos
    # guardados. torch.load lee el archivo con los valores numericos de cada
    # peso, y load_state_dict los vuelca dentro de la red recien creada.
    # map_location="cpu" fuerza a que los pesos se carguen en la memoria del
    # procesador, sin importar en que dispositivo (CPU o GPU) hayan sido
    # entrenados originalmente.
    modelo = crear_modelo_torchvision(configuracion["peso"], cantidad_de_clases)
    modelo.load_state_dict(torch.load(ruta_pesos, map_location="cpu"))
    # eval() pone la red en modo evaluacion: es el modo opuesto a train(), en
    # el que la red devuelve predicciones en lugar de perdidas, y en el que
    # las capas que se comportan distinto en entrenamiento (como las de
    # normalizacion) usan sus estadisticas ya fijadas.
    modelo.eval()
    return modelo


def predecir(modelo, ruta_imagen):
    """
    Corre una red de Torchvision sobre una imagen y devuelve las cajas, la
    confianza y la clase de cada deteccion, en el mismo formato que usa el
    resto del proyecto sin importar la libreria.
    """
    # Para Torchvision hay que armar el tensor de la imagen a mano, de la
    # misma forma que se hace al entrenar.
    tensor = cargar_imagen_como_tensor(ruta_imagen)
    # torch.no_grad() evita que PyTorch calcule y guarde gradientes durante
    # la prediccion. Los gradientes solo hacen falta para entrenar (para
    # saber como corregir los pesos); calcularlos igual durante la
    # prediccion gastaria memoria y tiempo sin ningun beneficio.
    sin_gradiente = torch.no_grad()
    sin_gradiente.__enter__()
    # El modelo espera una lista de imagenes aunque sea una sola, y devuelve
    # una lista de resultados en el mismo orden.
    salida = modelo([tensor])[0]
    sin_gradiente.__exit__(None, None, None)

    cajas = salida["boxes"].cpu()
    confianzas = salida["scores"].cpu()
    # Se descuenta el uno que se habia sumado para dejar lugar al fondo
    clases = salida["labels"].cpu().to(torch.int64) - 1

    return cajas, confianzas, clases
