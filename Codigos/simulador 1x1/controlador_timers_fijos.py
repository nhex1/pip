# =====================================================================
# CONTROLADOR DE TIEMPOS FIJOS
# =====================================================================
# Usa el mismo esquema de estado que los otros dos controladores
# (estado / estado_objetivo / temporizador) para que el módulo de
# ambulancias pueda interrumpir a cualquiera de los tres de la misma
# manera.

def ejecutar_timer_fijo(estado, estado_objetivo, temporizador, tiempo_verde_n, tiempo_verde_o, tiempo_amarillo):
    nuevo_temporizador = temporizador + 1
    nuevo_estado = estado
    nuevo_objetivo = estado_objetivo

    if estado == 'N_VERDE' and nuevo_temporizador >= tiempo_verde_n:
        nuevo_estado = 'CAMBIANDO_AMARILLO'
        nuevo_objetivo = 'O_VERDE'
        nuevo_temporizador = 0

    elif estado == 'O_VERDE' and nuevo_temporizador >= tiempo_verde_o:
        nuevo_estado = 'CAMBIANDO_AMARILLO'
        nuevo_objetivo = 'N_VERDE'
        nuevo_temporizador = 0

    elif estado == 'CAMBIANDO_AMARILLO' and nuevo_temporizador >= tiempo_amarillo:
        nuevo_estado = estado_objetivo
        nuevo_objetivo = estado_objetivo
        nuevo_temporizador = 0

    return nuevo_estado, nuevo_objetivo, nuevo_temporizador
