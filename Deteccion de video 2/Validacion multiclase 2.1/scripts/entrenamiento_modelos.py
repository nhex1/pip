# -*- coding: utf-8 -*-
"""
entrenamiento_modelos.py
------------------------
Entrena las redes elegidas con el dataset de la maqueta y mide sus metricas.

Para elegir que red entrenar alcanza con modificar la lista REDES_A_ENTRENAR
que esta unas lineas mas abajo. Se puede poner una sola red, varias, o todas.

Cada red entrenada deja en su carpeta de resultados los pesos obtenidos y un
archivo con sus metricas, que despues levanta resultados_modelos.py para
armar las planillas.

Las condiciones de entrenamiento (epocas, tamano de imagen y tamano de lote)
son las mismas para todas las redes. Eso es lo que permite afirmar que la
unica diferencia entre una prueba y otra es la arquitectura.
"""

# json: para guardar las metricas de cada red en metricas.json.
# os: para construir rutas de archivos y carpetas.
# time: para cronometrar cuanto tarda el entrenamiento de cada red.
import json
import os
import time

# metricas: aporta evaluar(), que mide una red ya entrenada.
# modelos: aporta la lista de redes disponibles y las funciones para
# entrenarlas y volver a cargarlas.
import metricas
import modelos


# Carpeta de este script y, un nivel arriba, la carpeta donde se guardan los
# resultados de cada red (pesos y metricas).
CARPETA_SCRIPT = os.path.dirname(os.path.abspath(__file__))
CARPETA_RESULTADOS = os.path.join(CARPETA_SCRIPT, "..", "resultados")

# Redes a entrenar en esta corrida.
# Para entrenar todas de una vez: REDES_A_ENTRENAR = modelos.listar_modelos()
REDES_A_ENTRENAR = modelos.listar_modelos()

# Condiciones de entrenamiento, iguales para todas las redes de la lista:
#   - EPOCAS: cuantas veces se recorre el dataset de entrenamiento completo.
#   - TAMANO_DE_IMAGEN: a que resolucion (en pixeles) se redimensiona cada
#     imagen antes de entrar a la red.
#   - TAMANO_DE_LOTE: cuantas imagenes se procesan juntas en cada paso de
#     entrenamiento.
EPOCAS = 30
TAMANO_DE_IMAGEN = 640
TAMANO_DE_LOTE = 8


def guardar_metricas(nombre, metricas_obtenidas):
    """Guarda las metricas de una red en su carpeta de resultados."""
    carpeta = os.path.join(CARPETA_RESULTADOS, nombre)
    os.makedirs(carpeta, exist_ok=True)

    # Las metricas se guardan en formato JSON, que es texto plano y facil de
    # volver a leer despues con json.load, tanto desde Python (por ejemplo en
    # resultados_modelos.py) como abriendolo a mano para revisar un valor.
    archivo = open(os.path.join(carpeta, "metricas.json"), "w", encoding="utf-8")
    json.dump(metricas_obtenidas, archivo, indent=4, ensure_ascii=False)
    archivo.close()


def entrenar_una_red(nombre):
    """Entrena una red, la evalua y devuelve sus metricas."""
    # El encabezado impreso deja registro en la consola de que red se esta
    # entrenando y de que libreria proviene, para poder seguir el avance
    # cuando se entrenan varias redes seguidas.
    print("")
    print("======================================================================")
    print(" ENTRENANDO:", nombre, "(" + modelos.obtener_libreria(nombre) + ")")
    print("======================================================================")

    # Se cronometra el entrenamiento completo con perf_counter, que es un
    # reloj de alta precision pensado para medir duraciones (a diferencia de
    # time.time(), no se ve afectado si el reloj del sistema cambia).
    inicio = time.perf_counter()
    ruta_pesos = modelos.entrenar(
        nombre, CARPETA_RESULTADOS, EPOCAS, TAMANO_DE_IMAGEN, TAMANO_DE_LOTE
    )
    fin = time.perf_counter()
    segundos_de_entrenamiento = fin - inicio

    print("Entrenamiento terminado. Midiendo metricas sobre el 20% de validacion...")

    # Los pesos que devolvio el entrenamiento se vuelven a cargar como una
    # red lista para predecir (en vez de reusar el objeto recien entrenado)
    # para que la medicion arranque siempre desde el mismo estado que
    # despues, en otra corrida, va a usar recalcular_metricas.py.
    modelo_entrenado = modelos.cargar_entrenado(nombre, ruta_pesos)
    metricas_obtenidas = metricas.evaluar(nombre, modelo_entrenado)

    # A las metricas de deteccion se le agregan datos propios de esta
    # corrida de entrenamiento, que metricas.evaluar no puede conocer porque
    # solo mide sobre pesos ya entrenados.
    metricas_obtenidas["epocas"] = EPOCAS
    metricas_obtenidas["segundos_entrenamiento"] = round(segundos_de_entrenamiento, 1)
    metricas_obtenidas["parametros_M"] = round(
        modelos.contar_parametros(cargar_para_contar(nombre, modelo_entrenado)) / 1000000.0, 2
    )

    guardar_metricas(nombre, metricas_obtenidas)

    print("-> mAP50:", metricas_obtenidas["mAP50"],
          "| precision:", metricas_obtenidas["precision"],
          "| recall:", metricas_obtenidas["recall"],
          "|", metricas_obtenidas["ms_por_imagen"], "ms por imagen")

    return metricas_obtenidas


def cargar_para_contar(nombre, modelo_entrenado):
    """
    Devuelve el objeto de red sobre el que se pueden contar los parametros.
    Las redes de Ultralytics guardan la red real adentro del atributo "model".
    """
    # El objeto YOLO de Ultralytics es un envoltorio (wrapper) que ademas de
    # la red neuronal en si trae metodos de entrenamiento y prediccion. La
    # red neuronal pura, con la que se cuentan los parametros, esta guardada
    # adentro de ese envoltorio en el atributo "model". Las redes de
    # Torchvision, en cambio, ya son la red neuronal directamente.
    if modelos.obtener_libreria(nombre) == "ultralytics":
        return modelo_entrenado.model
    return modelo_entrenado


def main():
    # Encabezado inicial con un resumen de la corrida: cuantas redes se van a
    # entrenar y con que condiciones.
    print("======================================================================")
    print(" ENTRENAMIENTO DE REDES - DATASET DE LA MAQUETA")
    print(" Redes:", len(REDES_A_ENTRENAR), "| Epocas:", EPOCAS,
          "| Imagen:", TAMANO_DE_IMAGEN, "| Lote:", TAMANO_DE_LOTE)
    print("======================================================================")

    redes_terminadas = 0
    redes_con_error = 0

    # Se entrena cada red de la lista, una despues de la otra, dentro de la
    # misma ejecucion del script.
    for nombre in REDES_A_ENTRENAR:
        try:
            entrenar_una_red(nombre)
            redes_terminadas = redes_terminadas + 1
        except Exception as error:
            # Si una red falla se avisa y se sigue con la siguiente, para no
            # perder el trabajo de las que ya se entrenaron
            print("[OMITIDA]", nombre, "-", type(error).__name__, ":", error)
            redes_con_error = redes_con_error + 1

    print("")
    print("======================================================================")
    print(" Entrenamiento finalizado:", redes_terminadas, "redes listas,",
          redes_con_error, "con error")
    print(" Para armar las planillas, ejecutar resultados_modelos.py")
    print("======================================================================")


if __name__ == "__main__":
    main()
