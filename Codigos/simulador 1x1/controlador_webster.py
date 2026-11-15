import math

from configuracion import (CUADROS_POR_SEGUNDO, FLUJO_SATURACION, CICLO_MINIMO,
                           CICLO_MAXIMO, VERDE_MINIMO, SATURACION_MAXIMA)

# =====================================================================
# CONTROLADOR DE TIEMPO FIJO CON PLAN CALCULADO POR WEBSTER
# =====================================================================
# Se comporta igual que el controlador de timers fijos (recorre siempre
# el mismo ciclo sin medir nada de lo que pasa en la calle), pero los
# tiempos de verde no los carga el usuario a mano: los calcula con el
# método de Webster a partir de las tasas de llegada de cada acceso.
#
# El plan se recalcula al comienzo de cada ciclo. Si las tasas de
# llegada cambian durante la corrida (en la simulación se cambian con
# las flechas del teclado), el ciclo siguiente ya sale con el plan
# nuevo. Dentro de un mismo ciclo el plan no se toca, que es lo que
# distingue a este controlador de uno realimentado: responde a la
# demanda media declarada, no a la cola que hay en ese momento.


def _tasa_por_segundo(lambda_por_cuadro):
    """
    Pasa la tasa de llegada de vehículos por cuadro a vehículos por
    segundo.

    Los vehículos se generan cuadro a cuadro con una Poisson de media
    lambda: en cada cuadro entra un vehículo si esa Poisson da uno o
    más, lo que ocurre con probabilidad 1 - exp(-lambda). Multiplicando
    esa probabilidad por la cantidad de cuadros por segundo se obtiene
    la cantidad media de vehículos que llegan por segundo.
    """
    probabilidad_de_llegada = 1.0 - math.exp(-lambda_por_cuadro)
    return probabilidad_de_llegada * CUADROS_POR_SEGUNDO


def calcular_plan(lambda_n, lambda_o, tiempo_amarillo_en_cuadros):
    """
    Calcula el plan de tiempos con el método de Webster y lo devuelve
    en un diccionario, con los verdes ya convertidos a cuadros para que
    el bucle de simulación los pueda usar directamente.

    El tiempo perdido por ciclo es la suma de los entreverdes. En la
    semaforización que se releva para este trabajo no hay intervalo de
    todo rojo, así que el entreverde se reduce al amarillo y con dos
    fases el tiempo perdido es dos veces el amarillo.
    """
    amarillo_en_segundos = tiempo_amarillo_en_cuadros / CUADROS_POR_SEGUNDO
    tiempo_perdido = 2.0 * amarillo_en_segundos

    # Grado de saturación de cada acceso: cuánto de la capacidad del
    # acceso consume la demanda que llega a él.
    y_n = _tasa_por_segundo(lambda_n) / FLUJO_SATURACION
    y_o = _tasa_por_segundo(lambda_o) / FLUJO_SATURACION
    y_total = y_n + y_o

    # Con la intersección saturada la fórmula del ciclo óptimo no tiene
    # solución, porque su denominador se anula. En ese caso se recorta
    # el grado de saturación al máximo admitido y el ciclo queda en su
    # valor máximo: es el mejor plan de tiempo fijo posible, aunque la
    # cola crezca igual.
    saturado = y_total >= SATURACION_MAXIMA
    if saturado == True:
        y_usado = SATURACION_MAXIMA
    else:
        y_usado = y_total

    if y_total <= 0.0:
        # Sin demanda declarada el reparto es por mitades.
        ciclo = CICLO_MINIMO
        proporcion_n = 0.5
    else:
        ciclo = (1.5 * tiempo_perdido + 5.0) / (1.0 - y_usado)
        proporcion_n = y_n / y_total

    if ciclo < CICLO_MINIMO:
        ciclo = CICLO_MINIMO
    if ciclo > CICLO_MAXIMO:
        ciclo = CICLO_MAXIMO

    # El verde efectivo total es lo que queda del ciclo una vez
    # descontado el tiempo perdido, y se reparte entre los dos accesos
    # en proporción a sus grados de saturación.
    verde_total = ciclo - tiempo_perdido
    if verde_total < 2.0 * VERDE_MINIMO:
        verde_total = 2.0 * VERDE_MINIMO

    verde_n = verde_total * proporcion_n
    verde_o = verde_total - verde_n

    if verde_n < VERDE_MINIMO:
        verde_n = VERDE_MINIMO
    if verde_o < VERDE_MINIMO:
        verde_o = VERDE_MINIMO

    plan = {
        'verde_n_segundos': verde_n,
        'verde_o_segundos': verde_o,
        'ciclo_segundos': verde_n + verde_o + tiempo_perdido,
        'y_n': y_n,
        'y_o': y_o,
        'y_total': y_total,
        'saturado': saturado,
        'lambda_n': lambda_n,
        'lambda_o': lambda_o,
        'amarillo_en_cuadros': tiempo_amarillo_en_cuadros,
        # Los verdes en cuadros son los que consume el bucle.
        'verde_n': int(round(verde_n * CUADROS_POR_SEGUNDO)),
        'verde_o': int(round(verde_o * CUADROS_POR_SEGUNDO)),
    }
    return plan


def _plan_vencido(plan, lambda_n, lambda_o, tiempo_amarillo):
    """Indica si cambió algún dato de entrada desde que se calculó el plan."""
    if plan is None:
        return True
    if plan['lambda_n'] != lambda_n:
        return True
    if plan['lambda_o'] != lambda_o:
        return True
    if plan['amarillo_en_cuadros'] != tiempo_amarillo:
        return True
    return False


def ejecutar_webster(estado, estado_objetivo, temporizador, lambda_n, lambda_o,
                     tiempo_amarillo, plan):
    """
    Avanza un cuadro la máquina de estados del semáforo.

    Usa el mismo esquema estado / estado_objetivo / temporizador que el
    resto de los controladores, de modo que el módulo de prioridad
    pueda interrumpirlo igual que a los demás. Devuelve además el plan
    vigente, que el bucle vuelve a pasar en el cuadro siguiente.
    """
    # Al arrancar, o cuando cambió alguno de los datos de entrada, se
    # recalcula el plan. El recálculo se hace recién al comenzar un
    # verde norte, que es donde empieza el ciclo.
    if _plan_vencido(plan, lambda_n, lambda_o, tiempo_amarillo) and estado == 'N_VERDE' and temporizador == 0:
        plan = calcular_plan(lambda_n, lambda_o, tiempo_amarillo)

    if plan is None:
        plan = calcular_plan(lambda_n, lambda_o, tiempo_amarillo)

    nuevo_temporizador = temporizador + 1
    nuevo_estado = estado
    nuevo_objetivo = estado_objetivo

    if estado == 'N_VERDE' and nuevo_temporizador >= plan['verde_n']:
        nuevo_estado = 'CAMBIANDO_AMARILLO'
        nuevo_objetivo = 'O_VERDE'
        nuevo_temporizador = 0

    elif estado == 'O_VERDE' and nuevo_temporizador >= plan['verde_o']:
        nuevo_estado = 'CAMBIANDO_AMARILLO'
        nuevo_objetivo = 'N_VERDE'
        nuevo_temporizador = 0

    elif estado == 'CAMBIANDO_AMARILLO' and nuevo_temporizador >= tiempo_amarillo:
        nuevo_estado = estado_objetivo
        nuevo_objetivo = estado_objetivo
        nuevo_temporizador = 0
        # Al volver al verde norte se cierra el ciclo: si cambiaron las
        # tasas de llegada, el ciclo que arranca ya usa el plan nuevo.
        if nuevo_estado == 'N_VERDE' and _plan_vencido(plan, lambda_n, lambda_o, tiempo_amarillo):
            plan = calcular_plan(lambda_n, lambda_o, tiempo_amarillo)

    return nuevo_estado, nuevo_objetivo, nuevo_temporizador, plan
