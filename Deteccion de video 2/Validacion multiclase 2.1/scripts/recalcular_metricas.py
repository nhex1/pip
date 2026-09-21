# -*- coding: utf-8 -*-
"""
recalcular_metricas.py
----------------------
Vuelve a medir todas las redes que ya fueron entrenadas, sin volver a
entrenarlas.

Sirve cada vez que cambia el criterio de medicion: como los pesos de cada red
quedaron guardados durante el entrenamiento, recalcular las metricas sobre las
imagenes de validacion toma segundos, mientras que repetir los entrenamientos
tomaria horas.

Los datos propios del entrenamiento (cantidad de epocas y tiempo que tardo) se
conservan del archivo anterior, porque no se pueden volver a deducir a partir
de los pesos.
"""

# json: leer y escribir los archivos metricas.json.
# os: construir rutas de archivos y carpetas.
import json
import os

# metricas: aporta evaluar(), que corre una red sobre una particion de
# imagenes y devuelve sus metricas.
# modelos: aporta la lista de redes y la funcion para volver a cargar pesos
# ya entrenados.
import metricas
import modelos


# Carpeta de este script y, un nivel arriba, la carpeta de resultados donde
# cada red tiene su propia subcarpeta con pesos y metricas.
CARPETA_SCRIPT = os.path.dirname(os.path.abspath(__file__))
CARPETA_RESULTADOS = os.path.join(CARPETA_SCRIPT, "..", "resultados")

# Datos que provienen del entrenamiento y que hay que conservar tal cual
CLAVES_A_CONSERVAR = ["epocas", "segundos_entrenamiento", "parametros_M"]


def buscar_redes_entrenadas():
    """Devuelve los nombres de las redes que tienen pesos guardados."""
    nombres = []

    # Se recorren todas las redes declaradas en modelos.py y se conservan
    # solo las que ya dejaron un archivo de pesos "best.pt" en su carpeta de
    # resultados, es decir, las que efectivamente fueron entrenadas alguna
    # vez. best.pt es el nombre que tanto Ultralytics como el entrenamiento
    # manual de Torchvision (ver entrenar() en modelos_torchvision.py) usan
    # para guardar los pesos finales de una red.
    for nombre in modelos.listar_modelos():
        ruta_pesos = os.path.join(CARPETA_RESULTADOS, nombre, "weights", "best.pt")
        if os.path.exists(ruta_pesos):
            nombres.append(nombre)

    return nombres


def leer_metricas_anteriores(nombre):
    """Levanta el archivo de metricas previo, si existe."""
    ruta = os.path.join(CARPETA_RESULTADOS, nombre, "metricas.json")
    if not os.path.exists(ruta):
        # Sin archivo previo no hay nada que conservar; se devuelve un
        # diccionario vacio y mas adelante, en main(), simplemente no se
        # copia ningun dato viejo.
        return {}

    archivo = open(ruta, "r", encoding="utf-8")
    datos = json.load(archivo)
    archivo.close()
    return datos


def guardar_metricas(nombre, metricas_obtenidas):
    """Guarda las metricas actualizadas en la carpeta de la red."""
    ruta = os.path.join(CARPETA_RESULTADOS, nombre, "metricas.json")

    # Se sobreescribe por completo el archivo anterior con las metricas
    # recien calculadas (ya combinadas con los datos de entrenamiento que se
    # conservaron).
    archivo = open(ruta, "w", encoding="utf-8")
    json.dump(metricas_obtenidas, archivo, indent=4, ensure_ascii=False)
    archivo.close()


def main():
    nombres = buscar_redes_entrenadas()

    if len(nombres) == 0:
        print("No se encontraron redes entrenadas en", CARPETA_RESULTADOS)
        return

    print("Recalculando metricas de", len(nombres), "redes ya entrenadas")
    print("")

    for nombre in nombres:
        ruta_pesos = os.path.join(CARPETA_RESULTADOS, nombre, "weights", "best.pt")

        try:
            # Se cargan los pesos guardados como una red lista para predecir
            # y se la evalua de nuevo con la logica actual de metricas.py.
            # Esto no reentrena nada: solo vuelve a correr la red sobre las
            # imagenes de validacion y a calcular los numeros.
            modelo_entrenado = modelos.cargar_entrenado(nombre, ruta_pesos)
            metricas_nuevas = metricas.evaluar(nombre, modelo_entrenado)

            # Se recuperan los datos que solo se conocen al momento de entrenar
            metricas_anteriores = leer_metricas_anteriores(nombre)
            for clave in CLAVES_A_CONSERVAR:
                if clave in metricas_anteriores:
                    metricas_nuevas[clave] = metricas_anteriores[clave]

            guardar_metricas(nombre, metricas_nuevas)

            # Se muestra por pantalla un resumen de las metricas recalculadas
            # para poder revisarlas sin tener que abrir el archivo JSON.
            print(nombre)
            print("    mAP50:", metricas_nuevas["mAP50"],
                  "| mAP50-95:", metricas_nuevas["mAP50_95"])
            print("    precision:", metricas_nuevas["precision"],
                  "| recall:", metricas_nuevas["recall"],
                  "| F1:", metricas_nuevas["f1"],
                  "(umbral optimo:", str(metricas_nuevas["umbral_optimo"]) + ")")
            print("    AP50 por clase -> ambulancia:", metricas_nuevas.get("ap50_ambulancia"),
                  "| auto:", metricas_nuevas.get("ap50_auto"),
                  "| camion:", metricas_nuevas.get("ap50_camion"))
            print("")

        except Exception as error:
            # Si una red falla al recalcularse (por ejemplo, un archivo de
            # pesos daniado) se avisa y se sigue con la siguiente red.
            print("[OMITIDA]", nombre, "-", type(error).__name__, ":", error)
            print("")

    print("Listo. Para regenerar las planillas, ejecutar resultados_modelos.py")


if __name__ == "__main__":
    main()
