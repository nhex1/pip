# -*- coding: utf-8 -*-
"""
calibrar_saturacion.py
----------------------
Mide el flujo de saturacion del acceso y el tiempo perdido inicial.

Como se mide
------------
El flujo de saturacion no es la cantidad de vehiculos que pasan cuando hay
via libre: es la tasa a la que descarga una cola detenida apenas se le da
verde. Por eso la medicion tiene dos fases, igual que la definicion del
apartado 2.1.2:

  1. Luz roja. Entran vehiculos hasta armar una cola de varios autos
     detenidos contra la linea.
  2. Luz verde. Se anota el instante en que cada vehiculo cruza la linea.

La diferencia entre cruces consecutivos es el intervalo. Los primeros son
mas largos porque esos vehiculos tienen que arrancar desde cero; a partir
del cuarto o quinto el intervalo se estabiliza, y ese valor estable es el
intervalo de saturacion. Su inversa es el flujo de saturacion.

El tiempo perdido inicial no se mide aca. Los primeros vehiculos de la cola
estan mas cerca de la linea que los de atras, asi que su intervalo sale mas
corto por geometria y no por arranque, y la diferencia entre los primeros
intervalos y el estable no lo representa.

Hay que volver a correr este script cada vez que se cambie la velocidad, la
aceleracion, el largo del vehiculo o la separacion de seguridad, y
actualizar FLUJO_SATURACION_POR_HORA en configuracion.py con el resultado.
De ese numero dependen el plan que calcula Webster y el modelo de prediccion
de los dos controladores predictivos.
"""

import random

from configuracion import *
from vehiculo import Auto, TIEMPO_LIBRE_HASTA_CRUCE

# Cuantos vehiculos se ponen en la cola antes de dar verde.
LARGO_DE_LA_COLA = 12

# A partir de que vehiculo se considera que el intervalo ya se estabilizo.
# Los anteriores son los que arrancan desde cero y pagan el tiempo perdido.
PRIMERO_ESTABLE = 5

# Cuantas veces se repite el ciclo, para promediar.
REPETICIONES = 6


def un_ciclo(direccion='N'):
    """
    Arma una cola en rojo, da verde y devuelve los intervalos entre cruces
    consecutivos, en segundos.
    """
    autos = []

    # --- fase 1: formar la cola con la luz en rojo ---
    estado_rojo = 'O_VERDE' if direccion == 'N' else 'N_VERDE'
    cuadros = 0
    while len(autos) < LARGO_DE_LA_COLA and cuadros < 60 * CUADROS_POR_SEGUNDO:
        espacio_libre = True
        for auto in autos:
            if direccion == 'N' and auto.y < DISTANCIA_SEGURA:
                espacio_libre = False
            elif direccion == 'O' and auto.x < DISTANCIA_SEGURA:
                espacio_libre = False
        if espacio_libre == True:
            autos.append(Auto(direccion))
        for auto in autos:
            auto.mover(autos, estado_rojo)
        cuadros = cuadros + 1

    # Se deja que la cola termine de frenar del todo.
    for _ in range(2 * CUADROS_POR_SEGUNDO):
        for auto in autos:
            auto.mover(autos, estado_rojo)

    # --- fase 2: verde, y se anota cuando cruza cada uno ---
    estado_verde = 'N_VERDE' if direccion == 'N' else 'O_VERDE'
    cruces = []
    cuadro = 0
    limite = 60 * CUADROS_POR_SEGUNDO
    while len(cruces) < len(autos) and cuadro < limite:
        for auto in autos:
            ya = auto.cruzo
            auto.mover(autos, estado_verde)
            if ya == False and auto.cruzo == True:
                cruces.append(cuadro * DT)
        cuadro = cuadro + 1

    intervalos = []
    for indice in range(1, len(cruces)):
        intervalos.append(cruces[indice] - cruces[indice - 1])
    return intervalos


def main():
    random.seed(42)

    print("=" * 64)
    print("MEDICION DEL FLUJO DE SATURACION")
    print("Cola de " + str(LARGO_DE_LA_COLA) + " vehiculos formada en rojo, "
          "medida al dar verde.")
    print("=" * 64)
    print("")

    print("Parametros con los que se mide:")
    print("  Velocidad libre              : %6.1f km/h" % VELOCIDAD_LIBRE_KMH)
    print("  Aceleracion de arranque      : %6.2f m/s2" % ACELERACION_MS2)
    print("  Tiempo de reaccion           : %6.2f s" % REACCION_S)
    print("  Largo del vehiculo           : %6.1f m" % LARGO_AUTO_M)
    print("  Separacion de seguridad      : %6.1f m" % DISTANCIA_SEGURA_M)
    print("")

    todos = []
    for _ in range(REPETICIONES):
        todos.append(un_ciclo())

    cantidad = min(len(x) for x in todos)
    print("Intervalo entre cruces consecutivos, promedio de " +
          str(REPETICIONES) + " ciclos:")
    promedios = []
    for indice in range(cantidad):
        valores = [x[indice] for x in todos]
        promedio = sum(valores) / len(valores)
        promedios.append(promedio)
        marca = "  <- arranque" if indice + 2 <= PRIMERO_ESTABLE else ""
        print("  vehiculo %2d : %5.2f s%s" % (indice + 2, promedio, marca))

    estables = promedios[PRIMERO_ESTABLE - 2:]
    intervalo = sum(estables) / len(estables)
    flujo = 3600.0 / intervalo

    print("")
    print("Resultado:")
    print("  Intervalo de saturacion      : %6.2f s entre vehiculos" % intervalo)
    print("  Flujo de saturacion medido   : %6.0f veh/h" % flujo)
    print("  Tiempo libre hasta el cruce  : %6.2f s" % TIEMPO_LIBRE_HASTA_CRUCE)
    print("")

    print("Contraste con el valor cargado:")
    print("  configuracion.py declara     : %6.0f veh/h" % FLUJO_SATURACION_POR_HORA)
    porcentaje = abs(flujo - FLUJO_SATURACION_POR_HORA) / FLUJO_SATURACION_POR_HORA * 100.0
    print("  Diferencia                   : %6.1f %%" % porcentaje)
    print("")
    if porcentaje > 2.0:
        print("  ATENCION: hay que actualizar FLUJO_SATURACION_POR_HORA.")
    else:
        print("  El valor cargado coincide con el medido.")


if __name__ == '__main__':
    main()
