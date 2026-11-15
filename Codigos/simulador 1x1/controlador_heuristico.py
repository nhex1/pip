from configuracion import COLOR_LOTE

# =====================================================================
# LÓGICA DE CONTROL HEURÍSTICO POR VACIADO DE LOTES
# =====================================================================
# Misma idea que el controlador heurístico 1x1 original (fotografía un
# lote de autos esperando y no cambia de fase hasta vaciarlo), adaptado
# al esquema estado / estado_objetivo / temporizador compartido con los
# otros dos controladores. Las ambulancias nunca se pintan de negro,
# así el módulo de emergencia las puede detectar sin interferencias.
#
# ---------------------------------------------------------------------
# LA CONDICIÓN DE JUSTICIA
# ---------------------------------------------------------------------
# El controlador admite dos variantes, que se eligen con con_justicia.
# Las dos fotografían un lote y lo descargan completo; la diferencia
# está en lo que hacen cuando el lote se vacía.
#
# Con la condición de justicia, cede el paso siempre que el otro acceso
# tenga alguien esperando en la línea, sin mirar cuántos son ni cuántos
# le quedan a él. Ningún acceso puede quedarse con dos lotes seguidos
# mientras el otro espera, así que la espera de un vehículo queda
# acotada por lo que tarda en descargarse un lote del acceso contrario.
#
# Sin la condición de justicia, compara las dos colas y conserva el
# verde mientras la propia no sea menor que la del otro acceso. Eso le
# ahorra cambios de fase, y con ellos los arranques que cada cambio
# obliga a pagar, pero un acceso con demanda sostenidamente mayor puede
# dejar al otro esperando sin límite.
#
# Las dos variantes leen el acceso contrario de distinta manera, y es
# por lo que cada una necesita saber. A la primera le alcanza con saber
# si hay alguien esperando, que es justo lo que informa la espira. La
# segunda tiene que comparar los dos tamaños de cola, así que trabaja
# con la cantidad de vehículos de cada acceso.
#
# Las dos se comparan en el informe.


def _marcar_lote(autos):
    """Fotografía el lote: pinta de negro a los que van a cruzar en esta fase."""
    for auto in autos:
        if auto.cruzo == False and auto.es_ambulancia == False:
            auto.color = COLOR_LOTE


def _elegir_por_cola(sensor_n, sensor_o, cantidad_n, cantidad_o, ultimo_verde):
    """
    Elige a qué acceso le toca el verde: gana el que tiene la cola más
    larga y, si empatan, el que no lo tuvo la vez anterior.
    """
    if sensor_n == True and sensor_o == True:
        if cantidad_n > cantidad_o:
            return 'N'
        elif cantidad_o > cantidad_n:
            return 'O'
        else:
            if ultimo_verde == 'N':
                return 'O'
            else:
                return 'N'
    elif sensor_n == True:
        return 'N'
    elif sensor_o == True:
        return 'O'
    return None


def actualizar_maquina_estados(estado, estado_objetivo, ultimo_verde, temporizador,
    sensor_n, sensor_o, cantidad_n, cantidad_o, autos_n, autos_o, tiempo_amarillo,
    con_justicia=True):

    nuevo_estado = estado
    nuevo_objetivo = estado_objetivo
    nuevo_ultimo_verde = ultimo_verde
    nuevo_temporizador = temporizador

    # -----------------------------------------------------------------
    # ESTADO 1: TODO ROJO (esperando que lleguen autos)
    # -----------------------------------------------------------------
    if estado == 'TODO_ROJO':
        ganador = _elegir_por_cola(sensor_n, sensor_o, cantidad_n, cantidad_o, ultimo_verde)

        if ganador is not None:
            if ganador == 'N':
                nuevo_objetivo = 'N_VERDE'
                _marcar_lote(autos_n)
            else:
                nuevo_objetivo = 'O_VERDE'
                _marcar_lote(autos_o)

            nuevo_estado = 'CAMBIANDO_AMARILLO'
            nuevo_temporizador = 0

    # -----------------------------------------------------------------
    # ESTADO 2: TRANSICIÓN AMARILLA
    # -----------------------------------------------------------------
    elif estado == 'CAMBIANDO_AMARILLO':
        nuevo_temporizador = temporizador + 1
        if nuevo_temporizador > tiempo_amarillo:
            nuevo_estado = estado_objetivo
            nuevo_temporizador = 0

    # -----------------------------------------------------------------
    # ESTADOS 3 Y 4: VERDE ACTIVO EN UNO DE LOS DOS ACCESOS
    # -----------------------------------------------------------------
    elif estado == 'N_VERDE' or estado == 'O_VERDE':

        if estado == 'N_VERDE':
            propio = 'N'
            autos_propios = autos_n
            autos_del_otro = autos_o
            sensor_propio = sensor_n
            sensor_del_otro = sensor_o
            verde_del_otro = 'O_VERDE'
        else:
            propio = 'O'
            autos_propios = autos_o
            autos_del_otro = autos_n
            sensor_propio = sensor_o
            sensor_del_otro = sensor_n
            verde_del_otro = 'N_VERDE'

        nuevo_ultimo_verde = propio

        lote_vaciado = True
        for auto in autos_propios:
            if auto.cruzo == False and auto.color == COLOR_LOTE:
                lote_vaciado = False
                break

        if lote_vaciado == True:

            # ¿A quién le toca el verde del próximo lote?
            if con_justicia == True:
                # Cede siempre que el otro acceso tenga a alguien esperando,
                # sin mirar cuántos son.
                if sensor_del_otro == True:
                    siguiente = 'otro'
                elif sensor_propio == True:
                    siguiente = 'propio'
                else:
                    siguiente = None

            else:
                # Compara los dos tamaños de cola y conserva el verde
                # mientras la propia no sea menor. El empate se le deja al
                # que ya lo tiene, que es lo que ahorra el cambio de fase.
                if propio == 'N':
                    cola_propia = cantidad_n
                    cola_del_otro = cantidad_o
                else:
                    cola_propia = cantidad_o
                    cola_del_otro = cantidad_n

                if cola_propia == 0 and cola_del_otro == 0:
                    siguiente = None
                elif cola_del_otro > cola_propia:
                    siguiente = 'otro'
                else:
                    siguiente = 'propio'

            if siguiente == 'otro':
                nuevo_objetivo = verde_del_otro
                _marcar_lote(autos_del_otro)
                nuevo_estado = 'CAMBIANDO_AMARILLO'
                nuevo_temporizador = 0

            elif siguiente == 'propio':
                _marcar_lote(autos_propios)

            else:
                nuevo_objetivo = 'TODO_ROJO'
                nuevo_estado = 'CAMBIANDO_AMARILLO'
                nuevo_temporizador = 0

    return nuevo_estado, nuevo_objetivo, nuevo_ultimo_verde, nuevo_temporizador
