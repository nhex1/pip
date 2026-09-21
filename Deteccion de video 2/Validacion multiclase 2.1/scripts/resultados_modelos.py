# -*- coding: utf-8 -*-
"""
resultados_modelos.py
---------------------
Arma las planillas de Excel a partir de las metricas que dejo cada
entrenamiento.

Genera dos cosas:

  1) Una planilla por red, dentro de la carpeta de esa red, con todas sus
     variables medidas.
  2) Una planilla comparativa en la raiz de resultados, con una fila por red,
     ordenada de mejor a peor segun el mAP50-95.

Este script no entrena nada ni vuelve a medir: solo lee los archivos de
metricas ya guardados. Por eso se puede ejecutar todas las veces que haga
falta sin esperar horas de entrenamiento.
"""

# json: leer los archivos metricas.json que dejo cada red entrenada.
# os: rutas de archivos y carpetas.
import json
import os

# openpyxl: libreria para crear archivos de Excel (.xlsx) desde Python.
# Alignment, Font y PatternFill son clases suyas para darle formato a las
# celdas (centrado, negrita, color de fondo).
import openpyxl
from openpyxl.styles import Alignment
from openpyxl.styles import Font
from openpyxl.styles import PatternFill


CARPETA_SCRIPT = os.path.dirname(os.path.abspath(__file__))
CARPETA_RESULTADOS = os.path.join(CARPETA_SCRIPT, "..", "resultados")

# Columnas de la planilla: nombre interno y titulo que se muestra.
# El nombre interno (primer valor de cada tupla) es la clave con la que esa
# variable esta guardada en metricas.json; el titulo (segundo valor) es el
# texto legible que va a aparecer en el encabezado de la planilla. El orden
# de esta lista es tambien el orden en el que van a aparecer las columnas.
COLUMNAS = [
    ("red", "Arquitectura"),
    ("libreria", "Libreria"),
    ("parametros_M", "Parametros (M)"),
    ("mAP50", "mAP50"),
    ("mAP50_95", "mAP50-95"),
    ("mAP50_95_entrenamiento", "mAP50-95 (entrenamiento)"),
    ("brecha_mAP50_95", "Brecha mAP50-95"),
    ("ap50_ambulancia", "AP50 ambulancia"),
    ("ap50_ambulancia_entrenamiento", "AP50 ambulancia (entrenamiento)"),
    ("brecha_ap50_ambulancia", "Brecha ambulancia"),
    ("ap50_auto", "AP50 auto"),
    ("ap50_camion", "AP50 camion"),
    ("precision", "Precision"),
    ("recall", "Recall"),
    ("f1", "F1"),
    ("umbral_optimo", "Umbral optimo"),
    ("aciertos", "Aciertos"),
    ("falsas_alarmas", "Falsas alarmas"),
    ("objetos_perdidos", "Objetos perdidos"),
    ("ms_por_imagen", "Inferencia (ms)"),
    ("fps", "FPS"),
    ("epocas", "Epocas"),
    ("segundos_entrenamiento", "Entrenamiento (s)"),
    ("imagenes_validacion", "Imagenes de validacion"),
]

# Color de fondo del encabezado, en formato ARGB hexadecimal que usa
# openpyxl (dos digitos de transparencia seguidos de rojo, verde y azul):
# "FF305496" es un azul opaco.
COLOR_ENCABEZADO = "FF305496"


def buscar_metricas():
    """
    Recorre la carpeta de resultados y levanta el archivo de metricas de cada
    red que ya haya sido entrenada.
    """
    lista = []

    if not os.path.isdir(CARPETA_RESULTADOS):
        # Si la carpeta de resultados todavia no existe (por ejemplo, si
        # nunca se entreno ninguna red) se devuelve una lista vacia en lugar
        # de que os.listdir falle mas abajo.
        return lista

    # Cada subcarpeta de "resultados" corresponde a una red (por ejemplo
    # "yolov8n"). Se ordena alfabeticamente solo para que el recorrido sea
    # siempre igual entre corridas; el orden final de la planilla
    # comparativa se decide despues, por mAP50-95.
    for nombre_carpeta in sorted(os.listdir(CARPETA_RESULTADOS)):
        ruta_metricas = os.path.join(CARPETA_RESULTADOS, nombre_carpeta, "metricas.json")
        if not os.path.exists(ruta_metricas):
            # Una subcarpeta sin metricas.json no corresponde a una red
            # entrenada (o todavia no llego a medirse), asi que se la
            # descarta.
            continue

        archivo = open(ruta_metricas, "r", encoding="utf-8")
        datos = json.load(archivo)
        archivo.close()

        lista.append(datos)

    return lista


def dar_formato_encabezado(hoja, cantidad_de_columnas):
    """Resalta la primera fila de una hoja para que se lea como encabezado."""
    # PatternFill define el color de fondo de la celda; Font define el estilo
    # del texto (negrita y color blanco). Juntos hacen que la fila 1 se vea
    # como un encabezado resaltado en vez de una fila de datos mas.
    relleno = PatternFill(start_color=COLOR_ENCABEZADO, end_color=COLOR_ENCABEZADO, fill_type="solid")
    letra = Font(bold=True, color="FFFFFFFF")

    columna = 1
    while columna <= cantidad_de_columnas:
        celda = hoja.cell(row=1, column=columna)
        celda.fill = relleno
        celda.font = letra
        celda.alignment = Alignment(horizontal="center")
        columna = columna + 1


def ajustar_ancho(hoja):
    """Ensancha cada columna segun el texto mas largo que contiene."""
    # openpyxl no ajusta el ancho de columna automaticamente segun el
    # contenido, como si hace Excel al hacer doble clic en el borde de una
    # columna; hay que calcularlo a mano. Se recorre cada columna buscando
    # el texto mas largo que contiene y se usa ese largo (mas un margen de 4
    # caracteres) como ancho de columna.
    for columna in hoja.columns:
        ancho_maximo = 0
        letra_columna = columna[0].column_letter

        for celda in columna:
            if celda.value is None:
                continue
            largo = len(str(celda.value))
            if largo > ancho_maximo:
                ancho_maximo = largo

        hoja.column_dimensions[letra_columna].width = ancho_maximo + 4


def escribir_planilla_individual(metricas_de_la_red):
    """Escribe la planilla de una sola red, dentro de su propia carpeta."""
    nombre = metricas_de_la_red["red"]

    libro = openpyxl.Workbook()
    hoja = libro.active
    hoja.title = "Metricas"

    # Esta planilla se arma distinta a la comparativa: en vez de una fila por
    # red, tiene una fila por variable (dos columnas: nombre y valor), porque
    # solo describe una unica red en detalle.
    hoja.cell(row=1, column=1, value="Variable")
    hoja.cell(row=1, column=2, value="Valor")
    dar_formato_encabezado(hoja, 2)

    fila = 2
    for clave, titulo in COLUMNAS:
        if clave not in metricas_de_la_red:
            # No todas las redes tienen exactamente las mismas claves (por
            # ejemplo, una red que todavia no paso por
            # analisis_sobreajuste.py no tiene las claves de brecha), asi que
            # se omite la fila en lugar de escribir un valor vacio.
            continue
        hoja.cell(row=fila, column=1, value=titulo)
        hoja.cell(row=fila, column=2, value=metricas_de_la_red[clave])
        fila = fila + 1

    ajustar_ancho(hoja)

    ruta_salida = os.path.join(CARPETA_RESULTADOS, nombre, "metricas_" + nombre + ".xlsx")
    libro.save(ruta_salida)

    return ruta_salida


def obtener_map_para_ordenar(metricas_de_la_red):
    """Funcion auxiliar de ordenamiento: devuelve el mAP50-95 de una red."""
    return metricas_de_la_red["mAP50_95"]


def escribir_planilla_comparativa(lista_de_metricas):
    """Escribe la planilla que compara todas las redes entre si."""
    # Se ordena de mejor a peor segun el mAP50-95, que es la metrica mas
    # exigente y mas usada en la bibliografia para comparar arquitecturas de
    # deteccion, porque premia tanto acertar la clase como ubicar la caja con
    # precision en varios niveles de superposicion (no solo al 50%).
    # reverse=True ordena de mayor a menor, para que la mejor red quede
    # primera.
    lista_ordenada = list(lista_de_metricas)
    lista_ordenada.sort(key=obtener_map_para_ordenar, reverse=True)

    libro = openpyxl.Workbook()
    hoja = libro.active
    hoja.title = "Comparativa"

    # Primero se escribe la fila de encabezados, usando los titulos legibles
    # definidos en COLUMNAS (por ejemplo "mAP50-95" en vez de la clave interna
    # "mAP50_95").
    columna = 1
    for clave, titulo in COLUMNAS:
        hoja.cell(row=1, column=columna, value=titulo)
        columna = columna + 1

    dar_formato_encabezado(hoja, len(COLUMNAS))

    # Despues se escribe una fila por cada red, ya en el orden decidido
    # arriba. Si a alguna red le faltara alguna clave, se escribe una celda
    # vacia (get con "" por defecto) en lugar de que el script falle.
    fila = 2
    for metricas_de_la_red in lista_ordenada:
        columna = 1
        for clave, titulo in COLUMNAS:
            valor = metricas_de_la_red.get(clave, "")
            hoja.cell(row=fila, column=columna, value=valor)
            columna = columna + 1
        fila = fila + 1

    # freeze_panes="A2" deja fija la fila de encabezados al hacer scroll
    # hacia abajo en Excel, para poder seguir viendo a que corresponde cada
    # columna aunque la tabla tenga muchas filas.
    hoja.freeze_panes = "A2"
    ajustar_ancho(hoja)

    ruta_salida = os.path.join(CARPETA_RESULTADOS, "tabla_comparativa.xlsx")
    libro.save(ruta_salida)

    return ruta_salida


def main():
    # Se levantan las metricas de todas las redes que ya tengan un archivo
    # metricas.json guardado.
    lista_de_metricas = buscar_metricas()

    if len(lista_de_metricas) == 0:
        print("No se encontraron metricas. Primero hay que ejecutar entrenamiento_modelos.py")
        return

    print("Se encontraron metricas de", len(lista_de_metricas), "redes")
    print("")

    # Se escribe primero una planilla individual por cada red...
    for metricas_de_la_red in lista_de_metricas:
        ruta = escribir_planilla_individual(metricas_de_la_red)
        print("   planilla individual:", os.path.basename(ruta))

    # ...y despues la unica planilla comparativa, con todas las redes juntas.
    ruta_comparativa = escribir_planilla_comparativa(lista_de_metricas)

    print("")
    print("Planilla comparativa:", ruta_comparativa)


if __name__ == "__main__":
    main()
