# =====================================================================
# LÓGICA DE CONTROL DE LA INTERSECCIÓN
# =====================================================================

def actualizar_fase_semaforo(estado_actual, temporizador, tiempo_verde_n, tiempo_verde_o, tiempo_amarillo):
    """
    Máquina de estados simple de tiempo fijo.
    Devuelve el nuevo estado de la luz y el temporizador actualizado.
    
    Parámetros:
        tiempo_verde_n:  frames de verde para la calle Norte
        tiempo_verde_o:  frames de verde para la calle Oeste
        tiempo_amarillo: frames de amarillo (igual para ambas)
    """
    temporizador += 1
    nuevo_estado = estado_actual
    nuevo_temporizador = temporizador

    if estado_actual == 'N_VERDE':
        if temporizador > tiempo_verde_n:
            nuevo_estado = 'N_AMARILLO'
            nuevo_temporizador = 0
            
    elif estado_actual == 'N_AMARILLO':
        if temporizador > tiempo_amarillo:
            nuevo_estado = 'O_VERDE'
            nuevo_temporizador = 0
            
    elif estado_actual == 'O_VERDE':
        if temporizador > tiempo_verde_o:
            nuevo_estado = 'O_AMARILLO'
            nuevo_temporizador = 0
            
    elif estado_actual == 'O_AMARILLO':
        if temporizador > tiempo_amarillo:
            nuevo_estado = 'N_VERDE'
            nuevo_temporizador = 0

    return nuevo_estado, nuevo_temporizador