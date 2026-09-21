# -*- coding: utf-8 -*-
"""
analisis_sobreajuste.py
-----------------------
Mide cada red entrenada dos veces y compara los resultados.

  1) Sobre las 32 imagenes de ENTRENAMIENTO, que la red ya vio.
  2) Sobre las 8 imagenes de VALIDACION, que nunca vio.

Que significa cada una
----------------------
El resultado sobre entrenamiento no indica que tan bien detecta la red, sino
cuanto logro absorber de las imagenes que se le mostraron. Funciona como
referencia superior: en la practica un modelo no rinde mejor frente a datos
nuevos que frente a los datos con los que aprendio.

El resultado sobre validacion indica si lo aprendido sirve ante imagenes
nuevas, que es lo unico reportable como capacidad real de deteccion.

La diferencia entre ambos es la brecha de generalizacion:

  - Brecha chica  -> la red aprendio a detectar vehiculos.
  - Brecha grande -> la red memorizo las imagenes de entrenamiento en lugar
                     de aprender el concepto (sobreajuste).

Este analisis es particularmente relevante en este trabajo porque el conjunto
de entrenamiento es de apenas 32 imagenes, tamano en el cual el riesgo de
memorizacion es elevado.

No hace falta reentrenar: se reutilizan los pesos ya guardados.
"""

# json: para leer y escribir el archivo metricas.json de cada red.
# os: para construir rutas de archivos y carpetas de forma independiente del
# sistema operativo.
import json
import os

# metricas: aporta la funcion evaluar(), que corre una red sobre una
# particion de imagenes y devuelve sus metricas de deteccion.
# modelos: aporta la lista de redes declaradas y la funcion para volver a
# cargar los pesos ya entrenados.
import metricas
import modelos


# __file__ es la ruta de este mismo archivo. dirname(abspath(...)) obtiene la
# carpeta que lo contiene ("scripts"), sin importar desde donde se haya
# ejecutado el script.
CARPETA_SCRIPT = os.path.dirname(os.path.abspath(__file__))
# La carpeta de resultados esta un nivel arriba de "scripts", dentro de la
# carpeta del proyecto ("resultados").
CARPETA_RESULTADOS = os.path.join(CARPETA_SCRIPT, "..", "resultados")

# Metricas sobre las que se calcula la brecha
CLAVES_COMPARADAS = ["mAP50", "mAP50_95", "ap50_ambulancia"]


def buscar_redes_entrenadas():
    """Devuelve los nombres de las redes que tienen pesos guardados."""
    nombres = []
    # Se recorren todas las redes que existen en el diccionario MODELOS de
    # modelos.py, sin importar si fueron entrenadas o no.
    for nombre in modelos.listar_modelos():
        # best.pt es el archivo de pesos finales que deja tanto
        # modelos_ultralytics.py como modelos_torchvision.py. Su existencia
        # es la senal de que esa red ya fue entrenada.
        ruta_pesos = os.path.join(CARPETA_RESULTADOS, nombre, "weights", "best.pt")
        if os.path.exists(ruta_pesos):
            nombres.append(nombre)
    return nombres


def leer_metricas(nombre):
    """Levanta el archivo de metricas de una red."""
    ruta = os.path.join(CARPETA_RESULTADOS, nombre, "metricas.json")
    if not os.path.exists(ruta):
        # Si todavia no existe el archivo (por ejemplo, la primera vez que se
        # analiza una red) se devuelve un diccionario vacio, que main() va a
        # ir completando desde cero.
        return {}

    # Se abre el archivo, se lee su contenido como JSON y se lo convierte en
    # un diccionario de Python.
    archivo = open(ruta, "r", encoding="utf-8")
    datos = json.load(archivo)
    archivo.close()
    return datos


def guardar_metricas(nombre, datos):
    """Guarda el archivo de metricas actualizado."""
    ruta = os.path.join(CARPETA_RESULTADOS, nombre, "metricas.json")
    # Se abre el archivo en modo escritura ("w"), que reemplaza todo su
    # contenido anterior. indent=4 deja el JSON prolijamente indentado para
    # que se pueda leer a simple vista; ensure_ascii=False permite guardar
    # tildes y enies sin convertirlas en codigos de escape.
    archivo = open(ruta, "w", encoding="utf-8")
    json.dump(datos, archivo, indent=4, ensure_ascii=False)
    archivo.close()


def main():
    # Se arma primero la lista de redes candidatas: solo tiene sentido medir
    # el sobreajuste de una red que ya fue entrenada.
    nombres = buscar_redes_entrenadas()

    if len(nombres) == 0:
        print("No se encontraron redes entrenadas en", CARPETA_RESULTADOS)
        return

    print("======================================================================")
    print(" ANALISIS DE SOBREAJUSTE -", len(nombres), "redes")
    print(" Entrenamiento: 32 imagenes ya vistas | Validacion: 8 imagenes nuevas")
    print("======================================================================")
    print("")

    # Se procesa cada red entrenada, una por una.
    for nombre in nombres:
        ruta_pesos = os.path.join(CARPETA_RESULTADOS, nombre, "weights", "best.pt")

        try:
            # Se cargan los pesos guardados como una red lista para predecir.
            modelo_entrenado = modelos.cargar_entrenado(nombre, ruta_pesos)

            # Se evalua la misma red dos veces, cambiando solo la particion
            # de imagenes: metricas.evaluar acepta ese parametro justamente
            # para poder reusarla asi (ver su docstring en metricas.py).
            metricas_entrenamiento = metricas.evaluar(
                nombre, modelo_entrenado, metricas.NOMBRE_PARTICION_ENTRENAMIENTO
            )
            metricas_validacion = metricas.evaluar(
                nombre, modelo_entrenado, metricas.NOMBRE_PARTICION_VALIDACION
            )

            # Se parte del archivo de metricas que ya existia (con los datos
            # de entrenamiento como epocas y tiempo, que aca no se vuelven a
            # calcular) y se lo va completando.
            datos = leer_metricas(nombre)

            # Las metricas de validacion son las que ya venian usandose, se
            # actualizan por si el criterio de medicion cambio
            for clave in metricas_validacion:
                if clave not in ["particion"]:
                    datos[clave] = metricas_validacion[clave]

            # Las de entrenamiento se guardan con un sufijo que las distingue
            for clave in CLAVES_COMPARADAS:
                datos[clave + "_entrenamiento"] = metricas_entrenamiento[clave]

            datos["imagenes_entrenamiento"] = metricas_entrenamiento["imagenes_validacion"]

            # La brecha se informa como la caida desde el techo hacia validacion
            for clave in CLAVES_COMPARADAS:
                brecha = metricas_entrenamiento[clave] - metricas_validacion[clave]
                datos["brecha_" + clave] = round(brecha, 4)

            guardar_metricas(nombre, datos)

            # Se muestra por pantalla un resumen de las dos metricas mas
            # relevantes para juzgar sobreajuste: el mAP50-95 general y el
            # AP50 de la clase ambulancia en particular. El signo "+" en
            # "%+.4f" hace que la brecha se imprima siempre con su signo
            # (por ejemplo "+0.0500" o "-0.0500"), para ver de un vistazo si
            # el rendimiento cayo o, en un caso raro, subio, al pasar de
            # entrenamiento a validacion.
            print(nombre)
            print("    mAP50-95   entrenamiento: %.4f | validacion: %.4f | brecha: %+.4f" % (
                metricas_entrenamiento["mAP50_95"],
                metricas_validacion["mAP50_95"],
                datos["brecha_mAP50_95"],
            ))
            print("    ambulancia entrenamiento: %.4f | validacion: %.4f | brecha: %+.4f" % (
                metricas_entrenamiento["ap50_ambulancia"],
                metricas_validacion["ap50_ambulancia"],
                datos["brecha_ap50_ambulancia"],
            ))
            print("")

        except Exception as error:
            # Si una red falla (por ejemplo, por pesos corruptos) se avisa y
            # se sigue con la siguiente, en lugar de cortar todo el analisis
            # por culpa de una sola red.
            print("[OMITIDA]", nombre, "-", type(error).__name__, ":", error)
            print("")

    print("Listo. Para regenerar las planillas, ejecutar resultados_modelos.py")


if __name__ == "__main__":
    main()
