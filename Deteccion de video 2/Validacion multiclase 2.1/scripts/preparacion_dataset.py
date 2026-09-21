# -*- coding: utf-8 -*-
"""
preparacion_dataset.py
----------------------
Reconstruye el dataset de la maqueta a partir del export original de
Roboflow, que esta descomprimido en la carpeta "dataset/maqueta/roboflow".

El export de Roboflow trae dos particularidades que hay que corregir antes
de poder entrenar:

  1) Cada imagen y su etiqueta tienen un nombre largo agregado por Roboflow
     (por ejemplo "foto_001_jpg.rf.RJa7ZvuiFxKep3HdkrjU.jpg"). Aca se los
     renombra a un nombre limpio ("foto_001.jpg").

  2) Las etiquetas vienen como poligonos, que es el formato de segmentacion.
     Como en este trabajo se hace deteccion y no segmentacion, cada poligono
     se convierte a su rectangulo contenedor (bounding box).

Ademas, el script separa las imagenes en dos grupos: 80% para entrenamiento
y 20% para validacion. La separacion usa una semilla fija, de modo que
siempre produce exactamente el mismo reparto.

El resultado se escribe en "dataset/maqueta/", que es el unico dataset de
la maqueta que usa el resto del proyecto.
"""

# os: rutas de archivos y carpetas, independientes del sistema operativo.
# random: generador de numeros aleatorios, usado para mezclar el dataset.
# shutil: copiar archivos y borrar carpetas completas con su contenido.
import os
import random
import shutil

# Carpeta donde esta guardado este mismo script ("scripts").
CARPETA_SCRIPT = os.path.dirname(os.path.abspath(__file__))
# Carpeta del dataset de la maqueta, un nivel arriba de "scripts".
CARPETA_DATASET = os.path.join(CARPETA_SCRIPT, "..", "dataset", "maqueta")
# Carpeta con el export de Roboflow ya descomprimido a mano, dentro de la
# carpeta del dataset de la maqueta.
CARPETA_ORIGEN = os.path.join(CARPETA_DATASET, "roboflow")

# Nombres de las clases, en el mismo orden que el numero de clase que aparece
# en los archivos de etiquetas (0 = ambulancia, 1 = auto, 2 = camion).
LISTA_DE_CLASES = ["ambulancia", "auto", "camion"]
# Semilla del generador aleatorio: usar siempre el mismo numero garantiza que
# el sorteo de la particion 80/20 de mas abajo sea siempre identico.
SEMILLA = 42
# Fraccion de las imagenes que se reserva para validacion (el resto queda
# para entrenamiento).
PORCENTAJE_DE_VALIDACION = 0.2

# Nombres de las carpetas de cada particion, usados tanto para las carpetas
# reales en disco como para las claves "train" y "val" del data.yaml.
NOMBRE_PARTICION_ENTRENAMIENTO = "80% entrenamiento"
NOMBRE_PARTICION_VALIDACION = "20% validacion"


def convertir_poligono_a_bbox(coordenadas):
    """
    Recibe la lista de coordenadas de un poligono (x1, y1, x2, y2, ...) y
    devuelve el rectangulo que lo contiene, expresado como centro, ancho y
    alto, que es el formato que espera YOLO.
    """
    # Las coordenadas vienen intercaladas: la posicion 0 es la primera x, la
    # posicion 1 es la primera y, la posicion 2 es la segunda x, y asi
    # sucesivamente. Por eso las posiciones pares se guardan como x y las
    # impares como y.
    valores_x = []
    valores_y = []

    posicion = 0
    while posicion < len(coordenadas):
        if posicion % 2 == 0:
            valores_x.append(coordenadas[posicion])
        else:
            valores_y.append(coordenadas[posicion])
        posicion = posicion + 1

    # El rectangulo contenedor (bounding box) es el rectangulo mas chico que
    # cubre todos los vertices del poligono: va del minimo al maximo en cada
    # eje, sin importar la forma real del poligono.
    x_minimo = min(valores_x)
    x_maximo = max(valores_x)
    y_minimo = min(valores_y)
    y_maximo = max(valores_y)

    # YOLO no describe la caja por sus esquinas sino por su centro y su
    # tamano, asi que aca se hace esa conversion.
    ancho = x_maximo - x_minimo
    alto = y_maximo - y_minimo
    centro_x = x_minimo + ancho / 2.0
    centro_y = y_minimo + alto / 2.0

    return centro_x, centro_y, ancho, alto


def convertir_etiqueta(lineas_originales):
    """
    Convierte todas las lineas de un archivo de etiquetas. Las lineas que ya
    estan en formato bounding box (4 numeros) se dejan como estan.
    """
    lineas_convertidas = []

    # Cada linea del archivo de etiquetas representa un objeto anotado. El
    # primer valor de la linea es siempre el numero de clase; el resto son
    # las coordenadas de ese objeto.
    for linea in lineas_originales:
        partes = linea.strip().split()
        if len(partes) == 0:
            # Se ignoran las lineas vacias que pueda tener el archivo.
            continue

        clase = partes[0]

        coordenadas = []
        for texto in partes[1:]:
            coordenadas.append(float(texto))

        if len(coordenadas) == 4:
            # Ya son centro, ancho y alto (formato bounding box): no hace
            # falta convertir nada.
            lineas_convertidas.append(linea.strip())
        else:
            # Son mas de 4 numeros: es un poligono de segmentacion y hay que
            # reducirlo a su rectangulo contenedor.
            centro_x, centro_y, ancho, alto = convertir_poligono_a_bbox(coordenadas)
            # Se usan 6 decimales porque es la precision habitual con la que
            # Ultralytics escribe sus propias etiquetas normalizadas.
            linea_nueva = "%s %.6f %.6f %.6f %.6f" % (clase, centro_x, centro_y, ancho, alto)
            lineas_convertidas.append(linea_nueva)

    return lineas_convertidas


def buscar_pares(carpeta_origen):
    """
    Recorre la carpeta de origen y arma la lista de pares imagen/etiqueta.
    Devuelve una lista de tuplas (ruta_imagen, ruta_etiqueta, nombre_limpio).
    """
    pares = []

    # os.walk recorre la carpeta de origen y todas sus subcarpetas. El export
    # de Roboflow trae varias carpetas de nivel superior (por ejemplo train,
    # valid y test), y cada una tiene adentro una carpeta "images" con las
    # fotos y una carpeta "labels" con los archivos de texto de las
    # etiquetas. Como este script arma su propia particion 80/20 mas
    # adelante, no importa de que carpeta original venga cada imagen: todas
    # se juntan en una sola lista de pares.
    for carpeta_actual, subcarpetas, archivos in os.walk(carpeta_origen):
        for nombre_archivo in sorted(archivos):
            if not nombre_archivo.endswith(".jpg"):
                # Se recorren solo las imagenes; los archivos .txt de
                # etiquetas se buscan aparte, a partir del nombre de la
                # imagen.
                continue

            nombre_sin_extension = nombre_archivo[:-4]
            ruta_imagen = os.path.join(carpeta_actual, nombre_archivo)

            # La etiqueta esta en la carpeta hermana "labels"
            carpeta_padre = os.path.dirname(carpeta_actual)
            ruta_etiqueta = os.path.join(carpeta_padre, "labels", nombre_sin_extension + ".txt")

            if not os.path.exists(ruta_etiqueta):
                print("Aviso: no se encontro la etiqueta de", nombre_archivo)
                continue

            # El nombre limpio es la parte anterior a "_jpg.rf."
            nombre_limpio = nombre_sin_extension.split("_jpg.rf.")[0]
            pares.append((ruta_imagen, ruta_etiqueta, nombre_limpio))

    # Se ordena por nombre limpio para que el orden de la lista no dependa
    # del orden en que el sistema operativo devolvio los archivos, que puede
    # variar entre corridas. Esto es necesario para que, mas adelante, el
    # sorteo con semilla fija siempre parta de la misma lista y produzca
    # siempre el mismo reparto.
    pares.sort(key=obtener_nombre_limpio)
    return pares


def obtener_nombre_limpio(par):
    """
    Funcion auxiliar de ordenamiento: devuelve el nombre limpio del par.

    El metodo sort() de una lista necesita una funcion que, dado un
    elemento cualquiera de la lista (aca, una tupla de tres valores), le
    diga por cual valor ordenar. Como cada par es
    (ruta_imagen, ruta_etiqueta, nombre_limpio), esta funcion devuelve
    simplemente el tercer valor (indice 2), que es el nombre limpio.
    """
    return par[2]


def escribir_particion(pares, nombre_particion):
    """Copia las imagenes y escribe las etiquetas convertidas de una particion."""
    # Se crean, dentro del dataset final, las carpetas de imagenes y
    # etiquetas correspondientes a esta particion (por ejemplo
    # "images/80% entrenamiento" y "labels/80% entrenamiento").
    carpeta_imagenes = os.path.join(CARPETA_DATASET, "images", nombre_particion)
    carpeta_etiquetas = os.path.join(CARPETA_DATASET, "labels", nombre_particion)
    os.makedirs(carpeta_imagenes)
    os.makedirs(carpeta_etiquetas)

    for ruta_imagen, ruta_etiqueta, nombre_limpio in pares:
        # copy2 copia el archivo y ademas conserva su fecha de modificacion
        # original, a diferencia de una copia comun.
        shutil.copy2(ruta_imagen, os.path.join(carpeta_imagenes, nombre_limpio + ".jpg"))

        # Se lee el archivo de etiquetas original...
        archivo_entrada = open(ruta_etiqueta, "r", encoding="utf-8")
        lineas_originales = archivo_entrada.readlines()
        archivo_entrada.close()

        # ...se lo convierte (poligono a bounding box, si hace falta)...
        lineas_convertidas = convertir_etiqueta(lineas_originales)

        # ...y se escribe el resultado con el nombre limpio, dentro de la
        # carpeta de etiquetas de esta particion.
        archivo_salida = open(os.path.join(carpeta_etiquetas, nombre_limpio + ".txt"), "w", encoding="utf-8")
        archivo_salida.write("\n".join(lineas_convertidas) + "\n")
        archivo_salida.close()


def escribir_data_yaml():
    """
    Escribe el archivo de configuracion que Ultralytics necesita para saber
    donde estan las imagenes y como se llaman las clases.
    """
    # Las barras de Windows ("\") no son validas dentro de un YAML que
    # Ultralytics tenga que interpretar, por eso se las reemplaza por barras
    # normales ("/"), que funcionan en cualquier sistema operativo.
    ruta_absoluta = os.path.abspath(CARPETA_DATASET).replace("\\", "/")
    ruta_yaml = os.path.join(CARPETA_DATASET, "data.yaml")

    # El archivo data.yaml es el contrato que Ultralytics exige para
    # entrenar cualquier red YOLO:
    #   - "path" es la carpeta base del dataset.
    #   - "train" y "val" son, relativas a "path", las carpetas de imagenes
    #     de cada particion.
    #   - "nc" es la cantidad de clases (number of classes).
    #   - "names" es la lista con el nombre de cada clase, en el mismo orden
    #     que el numero de clase que aparece en los archivos de etiquetas
    #     (0 = ambulancia, 1 = auto, 2 = camion).
    archivo = open(ruta_yaml, "w", encoding="utf-8")
    archivo.write("# Dataset de la maqueta de semaforos\n")
    archivo.write("# Generado por preparacion_dataset.py a partir de origen_roboflow.zip\n")
    archivo.write("path: " + ruta_absoluta + "\n")
    archivo.write('train: "images/' + NOMBRE_PARTICION_ENTRENAMIENTO + '"\n')
    archivo.write('val: "images/' + NOMBRE_PARTICION_VALIDACION + '"\n')
    archivo.write("\n")
    archivo.write("nc: " + str(len(LISTA_DE_CLASES)) + "\n")
    archivo.write("names: " + str(LISTA_DE_CLASES) + "\n")
    archivo.close()


def main():
    # Paso 1: armar la lista completa de pares imagen/etiqueta encontrados en
    # la carpeta de origen, sin importar de que sub-carpeta del export hayan
    # salido.
    pares = buscar_pares(CARPETA_ORIGEN)
    print("Se encontraron", len(pares), "pares imagen/etiqueta")

    if len(pares) == 0:
        # Sin pares no hay nada que preparar, asi que se corta la ejecucion
        # con un codigo de error (SystemExit(1)), para que quede claro que
        # el script no genero un dataset valido.
        print("ERROR: la carpeta de origen no contenia imagenes")
        raise SystemExit(1)

    # Paso 2: mezclar la lista al azar antes de separarla en dos partes. Si
    # no se mezclara, la particion de validacion terminaria siendo siempre
    # las ultimas imagenes en orden alfabetico, lo cual podria sesgar la
    # medicion (por ejemplo, si las fotos de una misma clase quedaran juntas
    # por nombre).
    # El sorteo usa un generador propio con semilla fija, para que el reparto
    # sea siempre identico y el experimento se pueda repetir
    generador = random.Random(SEMILLA)
    generador.shuffle(pares)

    # Paso 3: calcular cuantas imagenes van a validacion (20%) y cuantas a
    # entrenamiento (el resto). Se fuerza un minimo de una imagen de
    # validacion para que la particion nunca quede vacia, aunque el dataset
    # sea muy chico.
    cantidad_validacion = round(len(pares) * PORCENTAJE_DE_VALIDACION)
    if cantidad_validacion < 1:
        cantidad_validacion = 1

    # Como la lista ya esta mezclada al azar, tomar los primeros N elementos
    # para validacion y el resto para entrenamiento es equivalente a hacer un
    # sorteo: no hay ningun criterio de orden que favorezca a un grupo sobre
    # el otro.
    pares_validacion = pares[0:cantidad_validacion]
    pares_entrenamiento = pares[cantidad_validacion:]

    # Se borran las particiones anteriores para no mezclar corridas
    for nombre_particion in [NOMBRE_PARTICION_ENTRENAMIENTO, NOMBRE_PARTICION_VALIDACION]:
        for tipo in ["images", "labels"]:
            ruta = os.path.join(CARPETA_DATASET, tipo, nombre_particion)
            if os.path.exists(ruta):
                shutil.rmtree(ruta)

    # Paso 4: escribir en disco cada particion (imagenes copiadas con nombre
    # limpio y etiquetas ya convertidas) y el archivo de configuracion que
    # Ultralytics necesita para encontrarlas.
    escribir_particion(pares_entrenamiento, NOMBRE_PARTICION_ENTRENAMIENTO)
    escribir_particion(pares_validacion, NOMBRE_PARTICION_VALIDACION)
    escribir_data_yaml()

    print("Dataset listo:")
    print("   ", len(pares_entrenamiento), "imagenes de entrenamiento")
    print("   ", len(pares_validacion), "imagenes de validacion")


if __name__ == "__main__":
    main()
