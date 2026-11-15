# -*- coding: utf-8 -*-
"""
planilla_evolucion.py
---------------------
Arma una planilla de Excel con la evolucion de las redes epoca por epoca,
para poder dibujar las curvas de todas juntas en un mismo grafico.

Lee lo que dejo entrenamiento_modelos.py en la carpeta de resultados:
  - historial.json : una fila por epoca con perdida, precision, recall,
                     mAP50 y mAP50-95.
  - metricas.json  : las metricas finales, el tiempo de entrenamiento y la
                     cantidad de parametros.

No entrena ni mide nada: solo lee archivos ya escritos, asi que se puede
ejecutar todas las veces que haga falta.

La planilla queda con una hoja de resumen y una hoja por metrica. En cada
hoja de metrica las filas son las epocas y las columnas las redes, que es la
forma en la que Excel arma el grafico de lineas directamente: se selecciona
el bloque entero y se inserta un grafico de lineas.
"""

import json
import os

import openpyxl
from openpyxl.styles import Alignment
from openpyxl.styles import Font
from openpyxl.styles import PatternFill


CARPETA_SCRIPT = os.path.dirname(os.path.abspath(__file__))
CARPETA_RESULTADOS = os.path.join(CARPETA_SCRIPT, "..", "resultados")
ARCHIVO_SALIDA = os.path.join(CARPETA_RESULTADOS, "evolucion.xlsx")

# Metricas que se vuelcan, una hoja por cada una.
#   clave en el historial, nombre de la hoja, titulo que se escribe arriba
METRICAS = [
    ("mAP50", "mAP50", "mAP con superposicion 0.5"),
    ("mAP50_95", "mAP50-95", "mAP promediado de 0.5 a 0.95"),
    ("precision", "Precision", "Precision"),
    ("recall", "Recall", "Recall"),
    ("perdida", "Perdida", "Perdida de entrenamiento "
                           "(no comparable entre familias)"),
]

RELLENO_TITULO = PatternFill("solid", fgColor="1F4E79")
LETRA_TITULO = Font(bold=True, color="FFFFFF")
LETRA_NEGRITA = Font(bold=True)


def leer_json(ruta):
    """Lee un archivo JSON, o devuelve None si no existe."""
    if not os.path.exists(ruta):
        return None
    archivo = open(ruta, "r", encoding="utf-8")
    contenido = json.load(archivo)
    archivo.close()
    return contenido


def buscar_redes():
    """
    Devuelve las redes que tienen historial, en orden alfabetico.

    Se recorre la carpeta de resultados en lugar de usar una lista fija, para
    que la planilla salga con lo que haya: si una red fallo o todavia no se
    entreno, simplemente no aparece.
    """
    encontradas = []
    if not os.path.exists(CARPETA_RESULTADOS):
        return encontradas
    for nombre in sorted(os.listdir(CARPETA_RESULTADOS)):
        carpeta = os.path.join(CARPETA_RESULTADOS, nombre)
        if not os.path.isdir(carpeta):
            continue
        historial = leer_json(os.path.join(carpeta, "historial.json"))
        if historial is None or len(historial) == 0:
            continue
        encontradas.append({
            "nombre": nombre,
            "historial": historial,
            "metricas": leer_json(os.path.join(carpeta, "metricas.json")),
        })
    return encontradas


def encabezar(hoja, fila, titulos):
    """Escribe una fila de encabezado con formato."""
    for columna in range(len(titulos)):
        celda = hoja.cell(row=fila, column=columna + 1, value=titulos[columna])
        celda.fill = RELLENO_TITULO
        celda.font = LETRA_TITULO
        celda.alignment = Alignment(horizontal="center")


def ajustar_anchos(hoja, anchos):
    """Fija el ancho de las primeras columnas."""
    for indice in range(len(anchos)):
        letra = openpyxl.utils.get_column_letter(indice + 1)
        hoja.column_dimensions[letra].width = anchos[indice]


def hoja_resumen(libro, redes):
    """Una fila por red, con las metricas finales y el tiempo que tardo."""
    hoja = libro.active
    hoja.title = "Resumen"

    titulos = ["Red", "Libreria", "Parametros (M)", "Epocas",
               "Entrenamiento (min)", "Midiendo durante el entren. (min)",
               "mAP50", "mAP50-95", "Precision", "Recall", "F1",
               "ms por imagen", "FPS",
               "AP50 Auto", "AP50 Colectivo", "AP50 Moto", "AP50 Ambulancia",
               "Imagenes de validacion"]
    encabezar(hoja, 1, titulos)

    fila = 2
    for red in redes:
        m = red["metricas"]
        if m is None:
            m = {}

        def dato(clave):
            if clave in m:
                return m[clave]
            return ""

        segundos_midiendo = m.get("segundos_midiendo_durante_entrenamiento", None)
        if segundos_midiendo is None:
            minutos_midiendo = ""
        else:
            minutos_midiendo = round(segundos_midiendo / 60.0, 1)

        valores = [red["nombre"], dato("libreria"), dato("parametros_M"),
                   dato("epocas"), dato("minutos_entrenamiento"), minutos_midiendo,
                   dato("mAP50"), dato("mAP50_95"), dato("precision"),
                   dato("recall"), dato("f1"), dato("ms_por_imagen"), dato("fps"),
                   dato("ap50_Auto"), dato("ap50_Colectivo"), dato("ap50_Moto"),
                   dato("ap50_Ambulancia"), dato("imagenes_validacion")]

        for columna in range(len(valores)):
            hoja.cell(row=fila, column=columna + 1, value=valores[columna])
        hoja.cell(row=fila, column=1).font = LETRA_NEGRITA
        fila = fila + 1

    # La ambulancia no tiene ejemplos en validacion, asi que su AP50 es cero
    # por falta de datos y no por desempeno. Se aclara debajo de la tabla
    # para que nadie lo lea como un resultado.
    fila = fila + 1
    aviso = ("La columna AP50 Ambulancia vale cero porque la particion de "
             "validacion no tiene ninguna ambulancia: sus siete apariciones "
             "son un mismo vehiculo y quedan todas en entrenamiento. No es "
             "un resultado de desempeno.")
    hoja.cell(row=fila, column=1, value=aviso).font = Font(italic=True)

    ajustar_anchos(hoja, [24, 13, 15, 9, 20, 28, 10, 11, 11, 10, 9, 14, 8,
                          12, 15, 11, 17, 20])
    hoja.freeze_panes = "B2"


def hoja_de_metrica(libro, redes, clave, nombre_hoja, titulo):
    """
    Una hoja por metrica: filas las epocas, columnas las redes.

    Es la forma mas comoda para graficar en Excel, porque se selecciona el
    bloque entero y se inserta un grafico de lineas sin reordenar nada.
    """
    hoja = libro.create_sheet(nombre_hoja)

    celda = hoja.cell(row=1, column=1, value=titulo)
    celda.font = LETRA_NEGRITA

    titulos = ["Epoca"]
    for red in redes:
        titulos.append(red["nombre"])
    encabezar(hoja, 2, titulos)

    # Cantidad de epocas de la red que mas tenga: si alguna corrio menos,
    # sus celdas quedan vacias y la linea del grafico se corta ahi.
    maximo = 0
    for red in redes:
        if len(red["historial"]) > maximo:
            maximo = len(red["historial"])

    for indice in range(maximo):
        fila = indice + 3
        hoja.cell(row=fila, column=1, value=indice + 1)
        for posicion in range(len(redes)):
            historial = redes[posicion]["historial"]
            if indice >= len(historial):
                continue
            valor = historial[indice].get(clave, None)
            if valor is None:
                continue
            hoja.cell(row=fila, column=posicion + 2, value=round(float(valor), 5))

    anchos = [9]
    for red in redes:
        anchos.append(max(12, len(red["nombre"]) + 2))
    ajustar_anchos(hoja, anchos)
    hoja.freeze_panes = "B3"


def main():
    print("=" * 70)
    print(" PLANILLA DE EVOLUCION")
    print("=" * 70)

    redes = buscar_redes()
    if len(redes) == 0:
        print("No se encontro ningun historial.json en:")
        print("  " + os.path.abspath(CARPETA_RESULTADOS))
        print("Hay que correr entrenamiento_modelos.py primero.")
        return

    print("")
    print("Redes encontradas:")
    for red in redes:
        print("  " + red["nombre"].ljust(26) +
              str(len(red["historial"])).rjust(4) + " epocas registradas")

    libro = openpyxl.Workbook()
    hoja_resumen(libro, redes)
    for clave, nombre_hoja, titulo in METRICAS:
        hoja_de_metrica(libro, redes, clave, nombre_hoja, titulo)
    libro.save(ARCHIVO_SALIDA)

    print("")
    print("Planilla escrita en:")
    print("  " + os.path.abspath(ARCHIVO_SALIDA))
    print("")
    print("Para el grafico: abrir la hoja de la metrica que se quiera, "
          "seleccionar el bloque")
    print("desde el encabezado hasta la ultima fila e insertar un grafico "
          "de lineas.")


if __name__ == "__main__":
    main()
