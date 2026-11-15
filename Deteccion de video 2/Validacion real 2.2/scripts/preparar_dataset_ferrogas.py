# -*- coding: utf-8 -*-
"""
preparar_dataset_ferrogas.py
----------------------------
Arma el dataset de Ferrogas en el formato y la ubicacion que espera el banco
de pruebas de "Validacion multiclase 2.1", para que las cuatro arquitecturas
se entrenen y se midan sobre el mismo conjunto y la misma particion.

Como se arma la particion
-------------------------
Barajar cuadro por cuadro no sirve: como se extrae uno cada cinco segundos,
dos cuadros consecutivos comparten los mismos vehiculos y el mismo fondo, de
modo que la red encontraria en validacion casi las mismas imagenes con las
que entreno y las metricas saldrian infladas.

Un corte unico al final tampoco sirve. Los vehiculos estan agrupados en el
tiempo: en los ultimos cinco minutos del video casi no pasan colectivos, asi
que esa clase quedaria con cuatro recuadros en validacion y su AP no
significaria nada.

La particion se hace entonces por bloques. El video se divide en diez tramos
contiguos y dos de ellos van completos a validacion. Adentro de cada bloque
los cuadros se quedan juntos, de modo que los vehiculos de validacion no son
los de entrenamiento; y al tomar dos tramos de partes distintas del video,
las proporciones de clases se parecen de los dos lados.

Que dos bloques van a validacion no se elige a mano: se prueban todas las
combinaciones y se queda la que deja a cada clase mas cerca del 20 %. El
criterio se calcula sobre las etiquetas, antes de entrenar, asi que no
depende de ningun resultado.

En los bordes de cada bloque de validacion se descarta un cuadro de cada
lado, porque un vehiculo que esta cruzando justo en ese instante podria
aparecer de los dos lados de la particion.

La ambulancia
-------------
Sus siete apariciones son un mismo vehiculo y estan en los cuadros 3 a 9, o
sea en el primer bloque. Ese bloque se fuerza a entrenamiento: con un solo
vehiculo, mandarlo a validacion dejaria a la red sin poder aprender la clase
y tampoco permitiria medirla. Validacion queda sin ambulancias y el AP de
esa clase no se reporta.
"""

import os
import glob
import shutil

# ---------------------------------------------------------------------
# UBICACIONES
# ---------------------------------------------------------------------
CARPETA_SCRIPT = os.path.dirname(os.path.abspath(__file__))

# De donde salen los cuadros etiquetados a mano con anotador_yolo.py.
CARPETA_ORIGEN = os.path.join(CARPETA_SCRIPT, "..", "dataset", "raw",
                              "capturas ferrogas")

# Donde los espera el banco de pruebas. Se escribe ahi, y con los mismos
# nombres de particion que usa el banco, para que entrenamiento_modelos.py
# pueda medir las cuatro redes sin ningun caso especial.
CARPETA_DESTINO = os.path.join(CARPETA_SCRIPT, "..", "..",
                               "Validacion multiclase 2.1", "dataset", "ferrogas")

# ---------------------------------------------------------------------
# CLASES Y PARTICION
# ---------------------------------------------------------------------
# El orden es el que usan los archivos de etiquetas: la clase 0 es Auto, la
# 1 Colectivo, la 2 Moto y la 3 Ambulancia. Cambiarlo invalida todas las
# etiquetas ya escritas.
LISTA_DE_CLASES = ["Auto", "Colectivo", "Moto", "Ambulancia"]

NOMBRE_ENTRENAMIENTO = "80% entrenamiento"
NOMBRE_VALIDACION = "20% validacion"

# En cuantos tramos contiguos se parte el video, y cuantos de esos tramos
# van completos a validacion. Diez bloques sobre 297 cuadros dan tramos de
# unos 30 cuadros, o sea dos minutos y medio de video cada uno.
CANTIDAD_DE_BLOQUES = 10
BLOQUES_DE_VALIDACION = 2

# Fraccion de cada clase que se busca dejar en validacion.
FRACCION_OBJETIVO = 0.20

# Cuantos cuadros se descartan a cada lado de un borde de validacion.
CUADROS_DE_DESCARTE = 1

# Clases con demasiadas pocas instancias como para pedirles balance: se las
# deja fuera del criterio de eleccion y su bloque se fuerza a entrenamiento.
CLASES_SIN_BALANCE = [3]   # Ambulancia


def buscar_pares():
    """
    Arma la lista de cuadros etiquetados, ordenada por numero de cuadro.

    Solo entran los cuadros que tienen un .txt con contenido. Un .txt vacio
    o ausente significa que ese cuadro no se etiqueto, y una imagen sin
    etiquetas le ensenaria a la red que ahi no hay vehiculos.
    """
    pares = []
    for ruta_imagen in sorted(glob.glob(os.path.join(CARPETA_ORIGEN, "*.jpg"))):
        ruta_etiqueta = ruta_imagen[:-4] + ".txt"
        if os.path.exists(ruta_etiqueta) and os.path.getsize(ruta_etiqueta) > 0:
            pares.append((ruta_imagen, ruta_etiqueta))
    return pares


def contar_por_clase(rutas_de_etiquetas):
    """Cuenta cuantos recuadros de cada clase hay en una lista de etiquetas."""
    conteo = {}
    for indice in range(len(LISTA_DE_CLASES)):
        conteo[indice] = 0

    total = 0
    for ruta in rutas_de_etiquetas:
        archivo = open(ruta, "r", encoding="utf-8")
        for linea in archivo:
            partes = linea.strip().split()
            if len(partes) == 5:
                clase = int(partes[0])
                if clase in conteo:
                    conteo[clase] = conteo[clase] + 1
                    total = total + 1
        archivo.close()
    return conteo, total


def preparar_carpetas():
    """Crea las carpetas de destino, vaciando lo que haya de una corrida anterior."""
    for tipo in ["images", "labels"]:
        for particion in [NOMBRE_ENTRENAMIENTO, NOMBRE_VALIDACION]:
            carpeta = os.path.join(CARPETA_DESTINO, tipo, particion)
            if os.path.exists(carpeta):
                shutil.rmtree(carpeta)
            os.makedirs(carpeta)


def copiar(pares, particion):
    """Copia un grupo de cuadros a su particion."""
    for ruta_imagen, ruta_etiqueta in pares:
        shutil.copy(ruta_imagen, os.path.join(CARPETA_DESTINO, "images",
                                              particion,
                                              os.path.basename(ruta_imagen)))
        shutil.copy(ruta_etiqueta, os.path.join(CARPETA_DESTINO, "labels",
                                                particion,
                                                os.path.basename(ruta_etiqueta)))


def escribir_yaml():
    """
    Escribe el data.yaml que necesita Ultralytics.

    Torchvision no lo usa: para esas redes el dataset lo lee la clase
    Dataset de modelos_torchvision.py directamente de las carpetas.
    """
    ruta = os.path.join(CARPETA_DESTINO, "data.yaml")
    archivo = open(ruta, "w", encoding="utf-8")
    archivo.write("# Dataset de Ferrogas\n")
    archivo.write("# Generado por preparar_dataset_ferrogas.py\n")
    archivo.write("# Particion por tramos de tiempo, no aleatoria.\n")
    archivo.write("path: " + os.path.abspath(CARPETA_DESTINO).replace("\\", "/") + "\n")
    archivo.write("train: images/" + NOMBRE_ENTRENAMIENTO + "\n")
    archivo.write("val: images/" + NOMBRE_VALIDACION + "\n")
    archivo.write("nc: " + str(len(LISTA_DE_CLASES)) + "\n")
    archivo.write("names: " + str(LISTA_DE_CLASES) + "\n")
    archivo.close()
    return ruta


def informar(titulo, pares):
    """Imprime el detalle de una particion."""
    etiquetas = []
    for _, ruta_etiqueta in pares:
        etiquetas.append(ruta_etiqueta)
    conteo, total = contar_por_clase(etiquetas)

    primero = os.path.basename(pares[0][0])
    ultimo = os.path.basename(pares[-1][0])

    print("  " + titulo)
    print("    cuadros   : " + str(len(pares)) + "  (de " + primero +
          " a " + ultimo + ")")
    print("    recuadros : " + str(total))
    for indice in range(len(LISTA_DE_CLASES)):
        cantidad = conteo[indice]
        if total > 0:
            porcentaje = cantidad / total * 100.0
        else:
            porcentaje = 0.0
        marca = ""
        if cantidad == 0:
            marca = "   <-- sin ejemplos, su AP no se puede medir"
        print("      " + LISTA_DE_CLASES[indice].ljust(11) +
              str(cantidad).rjust(5) + "  (" + format(porcentaje, ".1f") + " %)" + marca)
    print("")


def armar_bloques(pares):
    """Parte la lista de cuadros en tramos contiguos del mismo tamano."""
    tamano = len(pares) // CANTIDAD_DE_BLOQUES
    bloques = []
    for indice in range(CANTIDAD_DE_BLOQUES):
        bloques.append(pares[indice * tamano:(indice + 1) * tamano])
    # Lo que sobra por la division entera se suma al ultimo bloque.
    bloques[-1] = bloques[-1] + pares[CANTIDAD_DE_BLOQUES * tamano:]
    return bloques


def clases_de(par):
    """Devuelve el conjunto de clases presentes en un cuadro."""
    presentes = set()
    archivo = open(par[1], "r", encoding="utf-8")
    for linea in archivo:
        partes = linea.strip().split()
        if len(partes) == 5:
            presentes.add(int(partes[0]))
    archivo.close()
    return presentes


def bloques_prohibidos(bloques):
    """
    Bloques que no pueden ir a validacion porque contienen alguna de las
    clases de muy baja frecuencia, que tienen que quedar en entrenamiento.
    """
    prohibidos = set()
    for indice in range(len(bloques)):
        for par in bloques[indice]:
            for clase in clases_de(par):
                if clase in CLASES_SIN_BALANCE:
                    prohibidos.add(indice)
    return prohibidos


def elegir_bloques(bloques, totales):
    """
    Prueba todas las combinaciones posibles y devuelve la que deja a cada
    clase mas cerca de FRACCION_OBJETIVO en validacion.

    Solo se miran las clases que tienen suficientes instancias como para
    pedirles balance. El criterio se calcula sobre las etiquetas, sin
    entrenar nada.
    """
    import itertools

    prohibidos = bloques_prohibidos(bloques)
    candidatas = []
    for indice in range(len(bloques)):
        if indice not in prohibidos:
            candidatas.append(indice)

    mejor_error = None
    mejor_seleccion = None
    tabla = []

    for seleccion in itertools.combinations(candidatas, BLOQUES_DE_VALIDACION):
        conteo, _ = contar_por_clase(etiquetas_de(seleccion, bloques))
        error = 0.0
        detalle = []
        for clase in range(len(LISTA_DE_CLASES)):
            if clase in CLASES_SIN_BALANCE or totales[clase] == 0:
                continue
            fraccion = conteo[clase] / totales[clase]
            error = error + abs(fraccion - FRACCION_OBJETIVO)
            detalle.append((clase, conteo[clase], fraccion))
        tabla.append((error, seleccion, detalle))
        if mejor_error is None or error < mejor_error:
            mejor_error = error
            mejor_seleccion = seleccion

    tabla.sort()
    return mejor_seleccion, tabla


def etiquetas_de(seleccion, bloques):
    """Rutas de etiquetas de los bloques elegidos."""
    rutas = []
    for indice in seleccion:
        for par in bloques[indice]:
            rutas.append(par[1])
    return rutas


def repartir(bloques, seleccion):
    """
    Devuelve (entrenamiento, validacion, descartados).

    Validacion son los bloques elegidos. Entrenamiento es todo lo demas,
    menos los cuadros pegados a un borde de validacion, que se descartan
    porque un vehiculo que cruza justo ahi podria aparecer de los dos lados.
    """
    validacion = []
    for indice in seleccion:
        validacion = validacion + bloques[indice]
    nombres_validacion = set()
    for par in validacion:
        nombres_validacion.add(par[0])

    todos = []
    for bloque in bloques:
        todos = todos + bloque

    entrenamiento = []
    descartados = []
    for posicion in range(len(todos)):
        par = todos[posicion]
        if par[0] in nombres_validacion:
            continue
        pegado = False
        for salto in range(1, CUADROS_DE_DESCARTE + 1):
            antes = posicion - salto
            despues = posicion + salto
            if antes >= 0 and todos[antes][0] in nombres_validacion:
                pegado = True
            if despues < len(todos) and todos[despues][0] in nombres_validacion:
                pegado = True
        if pegado:
            descartados.append(par)
        else:
            entrenamiento.append(par)

    return entrenamiento, validacion, descartados


def main():
    print("=" * 70)
    print(" PREPARACION DEL DATASET DE FERROGAS")
    print(" Particion por tramos de tiempo (no aleatoria)")
    print("=" * 70)
    print("")

    pares = buscar_pares()
    if len(pares) == 0:
        print("ERROR: no se encontraron cuadros etiquetados en:")
        print("  " + os.path.abspath(CARPETA_ORIGEN))
        return

    conteo_total, total_general = contar_por_clase([par[1] for par in pares])
    print("Cuadros etiquetados: " + str(len(pares)) +
          "   recuadros: " + str(total_general) + "\n")

    bloques = armar_bloques(pares)
    print("Bloques: " + str(CANTIDAD_DE_BLOQUES) + " tramos contiguos de ~" +
          str(len(bloques[0])) + " cuadros")

    prohibidos = bloques_prohibidos(bloques)
    if len(prohibidos) > 0:
        nombres = []
        for clase in CLASES_SIN_BALANCE:
            nombres.append(LISTA_DE_CLASES[clase])
        print("Bloques forzados a entrenamiento por contener " +
              ", ".join(nombres) + ": " + str(sorted(prohibidos)))

    seleccion, tabla = elegir_bloques(bloques, conteo_total)
    print("")
    print("Mejores combinaciones (fraccion de cada clase que queda en validacion):")
    for error, candidata, detalle in tabla[:4]:
        linea = "  bloques " + str(list(candidata)).ljust(9) + " "
        for clase, cantidad, fraccion in detalle:
            linea = linea + LISTA_DE_CLASES[clase][:4] + " " + \
                    format(fraccion * 100, "4.1f") + " %   "
        print(linea)
    print("")
    print("Elegidos para validacion: bloques " + str(list(seleccion)))
    print("")

    entrenamiento, validacion, descartados = repartir(bloques, seleccion)

    preparar_carpetas()
    copiar(entrenamiento, NOMBRE_ENTRENAMIENTO)
    copiar(validacion, NOMBRE_VALIDACION)
    ruta_yaml = escribir_yaml()

    informar(NOMBRE_ENTRENAMIENTO, entrenamiento)
    informar(NOMBRE_VALIDACION, validacion)
    print("Cuadros descartados en los bordes de validacion: " +
          str(len(descartados)))

    print("Escrito en:")
    print("  " + os.path.abspath(CARPETA_DESTINO))
    print("  " + os.path.abspath(ruta_yaml))
    print("")
    print("Siguiente paso: en modelos.py dejar")
    print('  LISTA_DE_CLASES = ["Auto", "Colectivo", "Moto", "Ambulancia"]')
    print("y en modelos_ultralytics.py y modelos_torchvision.py apuntar")
    print('  CARPETA_DATASET a "ferrogas" en lugar de "maqueta".')


if __name__ == "__main__":
    main()
