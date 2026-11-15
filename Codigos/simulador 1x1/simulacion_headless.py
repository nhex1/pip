import numpy as np
import random

from configuracion import *
from vehiculo import Auto
from paso_control import crear_estado_de_control, avanzar_un_cuadro, leer_estado

# =====================================================================
# SIMULACIÓN HEADLESS (misma lógica que main.py, sin ventana)
# =====================================================================
# Comparte con la simulación gráfica el módulo paso_control, de modo
# que las dos ejecutan exactamente el mismo lazo de decisión y los
# resultados de una coinciden con los de la otra.


def crear_arribos_pendientes():
    """
    Vehículos que ya fueron sorteados pero todavía no pudieron entrar.

    De cada uno se guarda cuánto lleva esperando afuera, no solamente
    cuántos son, para que esa espera viaje después con el vehículo que
    entra y entre en su demora en lugar de quedar en una bolsa común.
    """
    return {'N': [], 'O': [], 'amb_N': [], 'amb_O': []}


def _cantidad_pendiente(pendientes):
    return (len(pendientes['N']) + len(pendientes['O']) +
            len(pendientes['amb_N']) + len(pendientes['amb_O']))


def generar_arribos(autos, pendientes, lambda_n, lambda_o, lambda_amb_n, lambda_amb_o):
    """
    Sortea los arribos de este cuadro y mete en la calle a los que
    tengan lugar.

    Un vehículo sorteado que no entra no se descarta: queda esperando
    aguas arriba y entra en cuanto se libera el espacio. Descartarlo
    falsearía la comparación entre controladores, porque un plan que
    deja la cola más larga recibiría menos demanda y parecería mejor de
    lo que es. El tiempo que pasó esperando afuera se le suma a su
    demora cuando entra.
    """
    for direccion_actual in ['N', 'O']:
        if direccion_actual == 'N':
            lambda_auto_actual = lambda_n
            lambda_amb_actual = lambda_amb_n
        else:
            lambda_auto_actual = lambda_o
            lambda_amb_actual = lambda_amb_o

        # 1. Sorteo: lo que llega en este cuadro se suma a los pendientes,
        #    con el reloj de su espera en cero.
        if lambda_amb_actual > 0 and np.random.poisson(lambda_amb_actual) > 0:
            pendientes['amb_' + direccion_actual].append(0.0)
        elif np.random.poisson(lambda_auto_actual) > 0:
            pendientes[direccion_actual].append(0.0)

        # 2. Ingreso: entra uno por cuadro, si hay lugar. Las ambulancias
        #    tienen prioridad para entrar.
        espacio_libre = True
        for auto in autos:
            if auto.direccion == direccion_actual:
                if direccion_actual == 'N' and auto.y < DISTANCIA_SEGURA:
                    espacio_libre = False
                elif direccion_actual == 'O' and auto.x < DISTANCIA_SEGURA:
                    espacio_libre = False

        if espacio_libre == True:
            cola_de_ambulancias = pendientes['amb_' + direccion_actual]
            cola_de_autos = pendientes[direccion_actual]

            if len(cola_de_ambulancias) > 0:
                espera = cola_de_ambulancias.pop(0)
                nuevo = Auto(direccion_actual, es_ambulancia=True)
                nuevo.espera_aguas_arriba = espera
                autos.append(nuevo)
            elif len(cola_de_autos) > 0:
                espera = cola_de_autos.pop(0)
                nuevo = Auto(direccion_actual, es_ambulancia=False)
                nuevo.espera_aguas_arriba = espera
                autos.append(nuevo)

    # 3. Los que siguen esperando afuera suman un cuadro de espera.
    for clave in ('N', 'O', 'amb_N', 'amb_O'):
        cola = pendientes[clave]
        for indice in range(len(cola)):
            cola[indice] = cola[indice] + DT


def ejecutar_simulacion_headless(controlador, seed, parametros, frames_totales,
                                 frames_de_calentamiento=0):
    """
    Corre la simulación sin ventana y devuelve las medidas de la
    corrida.

    Se miden los viajes completos: los vehículos que entraron después
    del calentamiento y alcanzaron a cruzar antes de que termine la
    corrida. La demora de cada uno incluye el tiempo que esperó afuera
    para poder entrar, así que ningún tiempo de espera queda sin dueño.

    El calentamiento descarta el arranque. La calle empieza vacía y el
    semáforo empieza en el estado inicial de cada controlador, así que
    los primeros vehículos encuentran condiciones que no se repiten en
    el resto de la corrida y que no son las mismas para todos los
    controladores.

    Los vehículos que al terminar seguían esperando para entrar no
    entran en los promedios porque su viaje no terminó: se informan
    aparte, en sin_entrar. Si ese número crece con la duración de la
    corrida, el controlador no da abasto con esa demanda y entonces lo
    que hay que leer es el flujo despachado, no la demora.
    """
    random.seed(seed)
    np.random.seed(seed)

    autos = []
    pendientes = crear_arribos_pendientes()

    total_cruzaron = 0
    ambulancias_cruzadas = 0
    tiempo_detenido_total = 0.0    # tiempo con el vehículo parado
    demora_control_total = 0.0     # medida de ingeniería de tránsito

    # La demora se guarda además separada por acceso y se registra la
    # peor de todas. El promedio solo dice cuánto espera el conjunto; si
    # un controlador descarga un acceso a costa de dejar al otro
    # esperando, eso aparece en el reparto y en el máximo, no en el
    # promedio.
    demora_por_acceso = {'N': 0.0, 'O': 0.0}
    cruzados_por_acceso = {'N': 0, 'O': 0}
    demora_control_maxima = 0.0

    ctx = crear_estado_de_control(controlador)

    def registrar(auto):
        nonlocal total_cruzaron, ambulancias_cruzadas
        nonlocal demora_control_total, tiempo_detenido_total, demora_control_maxima

        total_cruzaron = total_cruzaron + 1
        if auto.es_ambulancia == True:
            ambulancias_cruzadas = ambulancias_cruzadas + 1

        demora = auto.espera_aguas_arriba
        if auto.demora_control is not None:
            demora = demora + auto.demora_control

        demora_control_total = demora_control_total + demora
        demora_por_acceso[auto.direccion] = demora_por_acceso[auto.direccion] + demora
        cruzados_por_acceso[auto.direccion] = cruzados_por_acceso[auto.direccion] + 1
        if demora > demora_control_maxima:
            demora_control_maxima = demora

        tiempo_detenido_total = tiempo_detenido_total + auto.tiempo_espera

    for numero_frame in range(frames_totales):

        lecturas = leer_estado(autos)
        avanzar_un_cuadro(ctx, controlador, lecturas, parametros)

        generar_arribos(autos, pendientes,
                        parametros['lambda_n'], parametros['lambda_o'],
                        parametros['lambda_amb_n'], parametros['lambda_amb_o'])

        # Se le pone fecha de ingreso a los que acaban de entrar, para
        # poder dejar afuera de la medición a los del calentamiento.
        for auto in autos:
            if hasattr(auto, 'medido') == False:
                auto.medido = (numero_frame >= frames_de_calentamiento)

        # Las listas por dirección se vuelven a armar después de generar,
        # para que los autos nuevos entren al radar de los que ya estaban.
        autos_n = []
        autos_o = []
        for auto in autos:
            if auto.direccion == 'N':
                autos_n.append(auto)
            else:
                autos_o.append(auto)

        autos_activos = []
        for auto in autos:
            if auto.direccion == 'N':
                auto.mover(autos_n, ctx['estado'])
            else:
                auto.mover(autos_o, ctx['estado'])

            dentro_limites_x = auto.x >= -100 and auto.x <= ANCHO + 100
            dentro_limites_y = auto.y >= -100 and auto.y <= ALTO + 100

            if dentro_limites_x and dentro_limites_y:
                autos_activos.append(auto)
                if auto.cruzo == True and hasattr(auto, 'contado') == False:
                    auto.contado = True
                    if auto.medido == True:
                        registrar(auto)

        autos = autos_activos

    minutos_medidos = (frames_totales - frames_de_calentamiento) * DT / 60.0
    if minutos_medidos > 0:
        flujo_cruzado_por_hora = total_cruzaron / minutos_medidos * 60.0
    else:
        flujo_cruzado_por_hora = 0.0

    if total_cruzaron > 0:
        tiempo_detenido_medio = tiempo_detenido_total / total_cruzaron
        demora_control_media = demora_control_total / total_cruzaron
    else:
        tiempo_detenido_medio = 0.0
        demora_control_media = 0.0

    demora_media_por_acceso = {}
    for acceso in ('N', 'O'):
        if cruzados_por_acceso[acceso] > 0:
            demora_media_por_acceso[acceso] = demora_por_acceso[acceso] / cruzados_por_acceso[acceso]
        else:
            demora_media_por_acceso[acceso] = 0.0

    return {
        'autos_cruzados': total_cruzaron,
        'minutos_medidos': minutos_medidos,
        'flujo_cruzado_por_hora': flujo_cruzado_por_hora,
        'ambulancias_cruzadas': ambulancias_cruzadas,
        'demora_acumulada': demora_control_total,
        'demora_media': tiempo_detenido_medio,
        'demora_control_media': demora_control_media,
        'demora_control_media_n': demora_media_por_acceso['N'],
        'demora_control_media_o': demora_media_por_acceso['O'],
        # Peor demora de un vehículo en toda la corrida: es lo que mide
        # si el controlador deja a alguien olvidado.
        'demora_control_maxima': demora_control_maxima,
        'cruzados_n': cruzados_por_acceso['N'],
        'cruzados_o': cruzados_por_acceso['O'],
        # Vehículos que al terminar seguían esperando para entrar: si
        # este número crece con el tiempo, la intersección no da abasto.
        'sin_entrar': _cantidad_pendiente(pendientes),
    }
