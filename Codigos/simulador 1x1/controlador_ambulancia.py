# =====================================================================
# MÓDULO DE EMERGENCIA: INTERRUPCIÓN POR AMBULANCIA
# =====================================================================
# Este módulo se ejecuta ANTES que el controlador elegido en el
# lanzador (timers fijos, heurístico o MPC2). Mientras haya una
# ambulancia esperando o cruzando, este módulo toma el control total
# del semáforo y el controlador normal queda pausado; cuando ya no
# queda ninguna ambulancia, el control se devuelve al controlador
# elegido, que sigue exactamente donde se había quedado.

def _iniciar_transicion_hacia(estado_actual, direccion_deseada):
    objetivo_deseado = direccion_deseada + '_VERDE'

    if estado_actual == objetivo_deseado:
        return objetivo_deseado, objetivo_deseado, 0

    return 'CAMBIANDO_AMARILLO', objetivo_deseado, 0


def gestionar_ambulancias(estado, estado_objetivo, temporizador, modo_ambulancia, direccion_ambulancia,
    hay_ambulancia_n, hay_ambulancia_o, tiempo_amarillo):

    if modo_ambulancia == False:
        if hay_ambulancia_n == False and hay_ambulancia_o == False:
            return estado, estado_objetivo, temporizador, False, direccion_ambulancia

        if hay_ambulancia_n == True:
            direccion_nueva = 'N'
        else:
            direccion_nueva = 'O'

        nuevo_estado, nuevo_objetivo, nuevo_temporizador = _iniciar_transicion_hacia(estado, direccion_nueva)
        return nuevo_estado, nuevo_objetivo, nuevo_temporizador, True, direccion_nueva

    # -------------------------------------------------------------
    # Ya había una emergencia en curso: se revisa si sigue vigente
    # -------------------------------------------------------------
    if direccion_ambulancia == 'N':
        hay_ambulancia_direccion_actual = hay_ambulancia_n
        hay_ambulancia_direccion_contraria = hay_ambulancia_o
        direccion_contraria = 'O'
    else:
        hay_ambulancia_direccion_actual = hay_ambulancia_o
        hay_ambulancia_direccion_contraria = hay_ambulancia_n
        direccion_contraria = 'N'

    if hay_ambulancia_direccion_actual == True:
        objetivo_deseado = direccion_ambulancia + '_VERDE'
        nuevo_temporizador = temporizador + 1

        if estado == 'CAMBIANDO_AMARILLO' and nuevo_temporizador >= tiempo_amarillo:
            return objetivo_deseado, objetivo_deseado, 0, True, direccion_ambulancia

        return estado, estado_objetivo, nuevo_temporizador, True, direccion_ambulancia

    if hay_ambulancia_direccion_contraria == True:
        nuevo_estado, nuevo_objetivo, nuevo_temporizador = _iniciar_transicion_hacia(estado, direccion_contraria)
        return nuevo_estado, nuevo_objetivo, nuevo_temporizador, True, direccion_contraria

    # No queda ninguna ambulancia esperando ni cruzando: se devuelve el
    # control al controlador seleccionado en el lanzador
    return estado, estado_objetivo, temporizador, False, direccion_ambulancia
