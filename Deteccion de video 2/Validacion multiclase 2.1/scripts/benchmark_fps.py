# -*- coding: utf-8 -*-
"""
benchmark_fps.py
----------------
Mide la velocidad real de cada red entrenada corriendola sobre el video de
Ferrogas, cuadro por cuadro, y reporta los valores que se usan para comparar
rendimiento: promedio, maximo, minimo y los percentiles bajos.

Por que no alcanza con el ms_por_imagen de metricas.json
--------------------------------------------------------
Esa medicion se hace con el umbral de confianza en 0.001, que es lo que
necesita el calculo del mAP para poder construir la curva completa. Con ese
umbral la supresion de no maximos tiene que filtrar miles de cajas de
confianza despreciable, trabajo que en uso real no existe. Aca se usa
UMBRAL_DE_CONFIANZA = 0.25, que es el valor con el que el detector se
desplegaria, de modo que los tiempos representan la carga real.

Que se mide
-----------
Por cada cuadro se cronometran dos cosas:
  - el tiempo de inferencia, que es lo que tarda la red sola;
  - el tiempo de cuadro, que agrega la lectura del video y la preparacion de
    la imagen, y es lo que determina a que ritmo puede correr el sistema.

Los primeros cuadros se descartan: la primera inferencia de cualquier red es
mucho mas lenta que las siguientes porque recien ahi se reservan los buffers
internos, y dejarla adentro ensucia el minimo.

Valores que reporta
-------------------
  promedio   : cuadros procesados dividido el tiempo total.
  maximo     : el cuadro mas rapido.
  minimo     : el cuadro mas lento. Es un solo cuadro, asi que es ruidoso.
  1 % lento  : promedio del 1 % de cuadros mas lentos.
  0,1 % lento: promedio del 0,1 % de cuadros mas lentos.

Los dos ultimos son los que valen para decidir: el minimo depende de un solo
cuadro desafortunado, mientras que el 1 % lento describe el peor
comportamiento sostenido, que es el que haria perder una decision del
controlador.

La ventana
----------
Mientras mide, el script muestra el video con las detecciones dibujadas y un
panel con los numeros en vivo. El dibujo y el mostrado quedan FUERA del
cronometro: se miden la lectura del cuadro y la inferencia, y recien despues
se dibuja. De otro modo el costo de pintar la ventana se sumaria al de la red
y los valores no representarian al sistema sin interfaz.

Con la ventana en foco:
  ESC o Q  pasa a la red siguiente
  espacio  pausa y reanuda
"""

import json
import os
import platform
import time

import cv2
import numpy as np
import torch

import modelos


CARPETA_SCRIPT = os.path.dirname(os.path.abspath(__file__))
CARPETA_RESULTADOS = os.path.join(CARPETA_SCRIPT, "..", "resultados")
RUTA_VIDEO = os.path.join(CARPETA_SCRIPT, "..", "..", "Validacion real 2.2",
                          "dataset", "raw", "WIN_20260810_14_33_26_Pro.mp4")
# Nombre del ensayo. Cada ensayo escribe su propio archivo, de modo que
# correr uno nuevo no pisa el anterior: son mediciones de experimentos
# distintos y no versiones de la misma.
#
#   "comparativa_arquitecturas" : las cuatro familias entre si
#   "recorte_p5"                : YOLOv8n completa contra la recortada
NOMBRE_DEL_ENSAYO = "recorte_p5"

# Redes de este ensayo.
REDES = ["yolov8n", "yolov8n_recortada"]

# Las del ensayo de arquitecturas, ya medidas:
# NOMBRE_DEL_ENSAYO = "comparativa_arquitecturas"
# REDES = ["yolov8n", "faster_rcnn_mobilenet", "ssd300_vgg16",
#          "ssdlite_mobilenet"]

ARCHIVO_SALIDA = os.path.join(CARPETA_RESULTADOS,
                              "fps_" + NOMBRE_DEL_ENSAYO + ".json")

# Cuantos segundos de video se procesan. A 30 cuadros por segundo, 60
# segundos son 1800 cuadros por red.
SEGUNDOS_DE_VIDEO = 60

# Umbral de confianza de uso real.
UMBRAL_DE_CONFIANZA = 0.25

# Cuadros de calentamiento que se descartan antes de empezar a medir.
CUADROS_DE_CALENTAMIENTO = 30

# Mostrar la ventana con el video y las detecciones. Ponerlo en False para
# una corrida limpia y desatendida: los numeros no cambian, pero sin ventana
# la computadora no gasta nada en pintar.
MOSTRAR_VENTANA = True
ANCHO_DE_VENTANA = 1280

# Solo se dibujan las cajas que superan este umbral. Es el mismo con el que
# corre la red, asi que no descarta trabajo ya hecho.
UMBRAL_PARA_DIBUJAR = UMBRAL_DE_CONFIANZA

COLORES_DE_CLASE = [
    (255, 120, 40),    # Auto       (azul en BGR)
    (60, 200, 60),     # Colectivo  (verde)
    (60, 60, 230),     # Moto       (rojo)
    (40, 200, 255),    # Ambulancia (amarillo)
]


def describir_equipo():
    """
    Anota en que maquina se midio.

    Los FPS no son una propiedad de la red sino de la red corriendo en un
    equipo: el mismo modelo da numeros distintos en una notebook y en un
    escritorio. Sin este dato la tabla no se puede interpretar ni repetir, y
    tampoco se puede mezclar con mediciones hechas en otra maquina.
    """
    if torch.cuda.is_available():
        dispositivo = "CUDA: " + torch.cuda.get_device_name(0)
    else:
        dispositivo = "CPU"

    procesador = platform.processor()
    if procesador == "":
        procesador = platform.machine()

    return {
        "procesador": procesador,
        "nucleos_logicos": os.cpu_count(),
        "hilos_de_torch": torch.get_num_threads(),
        "dispositivo": dispositivo,
        "sistema": platform.platform(),
        "version_de_torch": torch.__version__,
    }


def armar_inferencia(nombre, modelo):
    """
    Devuelve una funcion que recibe un cuadro de OpenCV y corre la red.

    Hace falta una por libreria porque modelos.predecir() recibe la ruta de
    un archivo y aca las imagenes vienen del video, ya en memoria: guardarlas
    en disco para volver a leerlas agregaria un tiempo que el sistema real no
    pagaria.
    """
    if modelos.obtener_libreria(nombre) == "ultralytics":
        def inferir(cuadro):
            salida = modelo.predict(cuadro, conf=UMBRAL_DE_CONFIANZA,
                                    verbose=False)[0]
            cajas = salida.boxes.xyxy.cpu().numpy()
            confianzas = salida.boxes.conf.cpu().numpy()
            clases = salida.boxes.cls.cpu().numpy().astype(int)
            return cajas, confianzas, clases
        return inferir

    def inferir(cuadro):
        imagen = cv2.cvtColor(cuadro, cv2.COLOR_BGR2RGB)
        tensor = torch.from_numpy(imagen).permute(2, 0, 1).float() / 255.0
        sin_gradiente = torch.no_grad()
        sin_gradiente.__enter__()
        salida = modelo([tensor])[0]
        sin_gradiente.__exit__(None, None, None)
        cajas = salida["boxes"].cpu().numpy()
        confianzas = salida["scores"].cpu().numpy()
        # Torchvision reserva la clase 0 para el fondo, asi que se descuenta.
        clases = salida["labels"].cpu().numpy().astype(int) - 1
        return cajas, confianzas, clases
    return inferir


def dibujar(cuadro, detecciones, nombre, en_vivo, promedio, lento, cuadro_actual,
            total_de_cuadros):
    """
    Dibuja las cajas y el panel de numeros sobre una copia del cuadro.

    Trabaja sobre una copia porque el cuadro original ya fue cronometrado y
    no hay que tocarlo.
    """
    lienzo = cuadro.copy()
    cajas, confianzas, clases = detecciones

    for indice in range(len(cajas)):
        if confianzas[indice] < UMBRAL_PARA_DIBUJAR:
            continue
        clase = int(clases[indice])
        if clase < 0 or clase >= len(modelos.LISTA_DE_CLASES):
            continue
        color = COLORES_DE_CLASE[clase % len(COLORES_DE_CLASE)]
        x1, y1, x2, y2 = [int(valor) for valor in cajas[indice][:4]]
        cv2.rectangle(lienzo, (x1, y1), (x2, y2), color, 2)
        etiqueta = modelos.LISTA_DE_CLASES[clase] + " " + format(confianzas[indice], ".2f")
        cv2.putText(lienzo, etiqueta, (x1, max(16, y1 - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

    # Panel con los numeros en vivo, sobre un rectangulo oscuro para que se
    # lea sin importar que haya debajo.
    lineas = [
        nombre,
        "cuadro " + str(cuadro_actual) + " de " + str(total_de_cuadros),
        "ahora    " + format(en_vivo, "6.1f") + " fps",
        "promedio " + format(promedio, "6.1f") + " fps",
        "1 % lento" + format(lento, "6.1f") + " fps",
    ]
    cv2.rectangle(lienzo, (10, 10), (330, 30 + 28 * len(lineas)), (0, 0, 0), -1)
    altura = 38
    for indice in range(len(lineas)):
        if indice == 0:
            color_texto = (40, 200, 255)
        else:
            color_texto = (255, 255, 255)
        cv2.putText(lienzo, lineas[indice], (22, altura),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color_texto, 2)
        altura = altura + 28

    return lienzo


def escalar(cuadro):
    """Achica el cuadro para que la ventana entre en pantalla."""
    if cuadro.shape[1] <= ANCHO_DE_VENTANA:
        return cuadro
    factor = ANCHO_DE_VENTANA / float(cuadro.shape[1])
    alto = int(cuadro.shape[0] * factor)
    return cv2.resize(cuadro, (ANCHO_DE_VENTANA, alto))


def fps_de_los_peores(tiempos, fraccion):
    """FPS promedio de la fraccion mas lenta. Devuelve 0 si todavia no hay datos."""
    if len(tiempos) == 0:
        return 0.0
    ordenados = sorted(tiempos, reverse=True)
    cuantos = max(1, int(round(len(ordenados) * fraccion)))
    peores = ordenados[:cuantos]
    return 1.0 / (sum(peores) / len(peores))


def resumir(tiempos):
    """Convierte una lista de tiempos por cuadro, en segundos, a los valores del reporte."""
    ordenados = sorted(tiempos, reverse=True)   # del mas lento al mas rapido
    cantidad = len(ordenados)

    def promedio_de_los_peores(fraccion):
        # Al menos un cuadro, aunque la fraccion de el menos de uno.
        cuantos = max(1, int(round(cantidad * fraccion)))
        peores = ordenados[:cuantos]
        return 1.0 / (sum(peores) / len(peores))

    total = sum(tiempos)
    return {
        "cuadros": cantidad,
        "segundos_medidos": round(total, 2),
        "fps_promedio": round(cantidad / total, 2),
        "fps_maximo": round(1.0 / min(tiempos), 2),
        "fps_minimo": round(1.0 / max(tiempos), 2),
        "fps_1_por_ciento_lento": round(promedio_de_los_peores(0.01), 2),
        "fps_0_1_por_ciento_lento": round(promedio_de_los_peores(0.001), 2),
        "ms_por_cuadro_promedio": round(total / cantidad * 1000.0, 2),
        "ms_por_cuadro_p95": round(ordenados[int(cantidad * 0.05)] * 1000.0, 2),
        "ms_por_cuadro_p99": round(ordenados[int(cantidad * 0.01)] * 1000.0, 2),
    }


def medir_una_red(nombre, cantidad_de_cuadros):
    """Corre una red sobre el video y devuelve sus tiempos."""
    ruta_pesos = os.path.join(CARPETA_RESULTADOS, nombre, "weights", "best.pt")
    if not os.path.exists(ruta_pesos):
        print("  [OMITIDA] no estan los pesos en " + ruta_pesos)
        return None

    modelo = modelos.cargar_entrenado(nombre, ruta_pesos)
    inferir = armar_inferencia(nombre, modelo)

    captura = cv2.VideoCapture(RUTA_VIDEO)
    if not captura.isOpened():
        print("  [OMITIDA] no se pudo abrir el video")
        return None

    if MOSTRAR_VENTANA:
        cv2.namedWindow("Benchmark", cv2.WINDOW_NORMAL)
        cv2.resizeWindow("Benchmark", ANCHO_DE_VENTANA, int(ANCHO_DE_VENTANA * 9 / 16))

    tiempos_de_cuadro = []
    tiempos_de_inferencia = []
    procesados = 0
    total = cantidad_de_cuadros + CUADROS_DE_CALENTAMIENTO
    pausado = False
    cortado = False

    while procesados < total:
        # ---------------- parte cronometrada ----------------
        arranque_cuadro = time.perf_counter()
        hay_cuadro, cuadro = captura.read()
        if not hay_cuadro:
            break

        arranque_inferencia = time.perf_counter()
        detecciones = inferir(cuadro)
        fin = time.perf_counter()
        # ------------- fin de la parte cronometrada ---------

        duracion_cuadro = fin - arranque_cuadro
        procesados = procesados + 1
        # Los cuadros de calentamiento se procesan pero no se cuentan.
        if procesados > CUADROS_DE_CALENTAMIENTO:
            tiempos_de_cuadro.append(duracion_cuadro)
            tiempos_de_inferencia.append(fin - arranque_inferencia)

        if MOSTRAR_VENTANA:
            if len(tiempos_de_cuadro) > 0:
                promedio = len(tiempos_de_cuadro) / sum(tiempos_de_cuadro)
            else:
                promedio = 0.0
            lienzo = dibujar(cuadro, detecciones, nombre, 1.0 / duracion_cuadro,
                             promedio, fps_de_los_peores(tiempos_de_cuadro, 0.01),
                             procesados, total)
            cv2.imshow("Benchmark", escalar(lienzo))

            tecla = cv2.waitKey(1) & 0xFF
            if tecla == 27 or tecla == ord("q"):
                cortado = True
                break
            if tecla == ord(" "):
                pausado = True
            while pausado:
                tecla = cv2.waitKey(50) & 0xFF
                if tecla == ord(" "):
                    pausado = False
                if tecla == 27 or tecla == ord("q"):
                    pausado = False
                    cortado = True
            if cortado:
                break

        if procesados % 100 == 0 and not MOSTRAR_VENTANA:
            print("    " + str(procesados) + " de " + str(total) + " cuadros")

    if MOSTRAR_VENTANA:
        cv2.destroyWindow("Benchmark")
    if cortado:
        print("    cortado a mano en el cuadro " + str(procesados))

    captura.release()

    if len(tiempos_de_cuadro) == 0:
        print("  [OMITIDA] no se proceso ningun cuadro")
        return None

    resultado = {"red": nombre, "libreria": modelos.obtener_libreria(nombre),
                 "umbral_de_confianza": UMBRAL_DE_CONFIANZA}
    resultado["cuadro_completo"] = resumir(tiempos_de_cuadro)
    resultado["solo_inferencia"] = resumir(tiempos_de_inferencia)
    return resultado


def main():
    cantidad = SEGUNDOS_DE_VIDEO * 30

    print("=" * 70)
    print(" BENCHMARK DE VELOCIDAD SOBRE EL VIDEO DE FERROGAS")
    print(" " + str(SEGUNDOS_DE_VIDEO) + " segundos de video = " +
          str(cantidad) + " cuadros por red, umbral " + str(UMBRAL_DE_CONFIANZA))
    print("=" * 70)

    if os.path.exists(ARCHIVO_SALIDA):
        print("")
        print(" ATENCION: ya existe " + os.path.basename(ARCHIVO_SALIDA) +
              " y se va a sobrescribir.")
        print(" Si es de otro ensayo, cambiar NOMBRE_DEL_ENSAYO antes de seguir.")

    equipo = describir_equipo()
    print("")
    print(" Equipo:")
    for clave in ["procesador", "nucleos_logicos", "hilos_de_torch",
                  "dispositivo", "version_de_torch"]:
        print("   " + clave.replace("_", " ").ljust(18) + str(equipo[clave]))

    if not os.path.exists(RUTA_VIDEO):
        print("")
        print("No se encontro el video en:")
        print("  " + os.path.abspath(RUTA_VIDEO))
        return

    resultados = []
    for nombre in REDES:
        print("")
        print("  " + nombre)
        try:
            medido = medir_una_red(nombre, cantidad)
        except Exception as error:
            print("  [OMITIDA] " + type(error).__name__ + ": " + str(error))
            medido = None
        if medido is not None:
            resultados.append(medido)
            c = medido["cuadro_completo"]
            print("    promedio " + str(c["fps_promedio"]) + " fps  |  " +
                  "1 % lento " + str(c["fps_1_por_ciento_lento"]) + " fps")

    archivo = open(ARCHIVO_SALIDA, "w", encoding="utf-8")
    json.dump({"ensayo": NOMBRE_DEL_ENSAYO,
               "equipo": equipo,
               "segundos_de_video": SEGUNDOS_DE_VIDEO,
               "umbral_de_confianza": UMBRAL_DE_CONFIANZA,
               "redes": resultados}, archivo, indent=4, ensure_ascii=False)
    archivo.close()

    print("")
    print("=" * 70)
    print(" RESUMEN (cuadro completo: lectura del video mas inferencia)")
    print("=" * 70)
    print("%-23s %9s %9s %9s %11s %11s" % (
        "red", "promedio", "maximo", "minimo", "1 % lento", "0,1 % lento"))
    print("-" * 78)
    for medido in resultados:
        c = medido["cuadro_completo"]
        print("%-23s %9.1f %9.1f %9.1f %11.1f %11.1f" % (
            medido["red"], c["fps_promedio"], c["fps_maximo"], c["fps_minimo"],
            c["fps_1_por_ciento_lento"], c["fps_0_1_por_ciento_lento"]))

    print("")
    print("Medido en: " + equipo["procesador"] + "  (" + equipo["dispositivo"] + ")")
    print("Guardado en: " + os.path.abspath(ARCHIVO_SALIDA))


if __name__ == "__main__":
    main()
