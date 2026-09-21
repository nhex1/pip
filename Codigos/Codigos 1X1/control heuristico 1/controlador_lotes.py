from configuracion import COLOR_LOTE

# =====================================================================
# LÓGICA DE CONTROL HEURÍSTICO POR VACIADO DE LOTES
# =====================================================================

def actualizar_maquina_estados(estado_actual, estado_objetivo, ultimo_verde, temporizador, 
    sensor_v, sensor_h, cantidad_v, cantidad_h, autos_verticales, autos_horizontales):
    """
    Evalúa la máquina de estados. Si corresponde, 'fotografía' un nuevo lote
    cambiando el color de los autos a negro.
    Devuelve los estados actualizados.
    """
    TIEMPO_AMARILLO = 90 # 1.5 segundos
    
    nuevo_estado = estado_actual
    nuevo_objetivo = estado_objetivo
    nuevo_ultimo_verde = ultimo_verde
    nuevo_temporizador = temporizador

    # -----------------------------------------------------------------
    # ESTADO 1: TODO ROJO (Esperando que lleguen autos)
    # -----------------------------------------------------------------
    if estado_actual == 'TODO_ROJO':
        # Si algún sensor detecta un auto
        if sensor_v == True or sensor_h == True:
            
            ganador = None
            
            # REGLAS DE DESEMPATE
            if sensor_v == True and sensor_h == True:
                if cantidad_v > cantidad_h:
                    ganador = 'V'
                elif cantidad_h > cantidad_v:
                    ganador = 'H'
                else:
                    # Si hay empate exacto, alterna para no castigar siempre al mismo
                    if ultimo_verde == 'V':
                        ganador = 'H'
                    else:
                        ganador = 'V'
            elif sensor_v == True:
                ganador = 'V'
            else:
                ganador = 'H'

            # EJECUCIÓN DEL GANADOR (Fotografía el lote)
            if ganador == 'V':
                nuevo_objetivo = 'V_VERDE'
                # Pinta de negro a todos los autos verticales que están esperando
                for auto in autos_verticales:
                    if auto.cruzo == False:
                        auto.color = COLOR_LOTE
            else:
                nuevo_objetivo = 'H_VERDE'
                # Pinta de negro a todos los autos horizontales que están esperando
                for auto in autos_horizontales:
                    if auto.cruzo == False:
                        auto.color = COLOR_LOTE
            
            # Inicia la transición
            nuevo_estado = 'CAMBIANDO_AMARILLO'
            nuevo_temporizador = 0

    # -----------------------------------------------------------------
    # ESTADO 2: TRANSICIÓN AMARILLA
    # -----------------------------------------------------------------
    elif estado_actual == 'CAMBIANDO_AMARILLO':
        nuevo_temporizador += 1
        if nuevo_temporizador > TIEMPO_AMARILLO:
            nuevo_estado = estado_objetivo 
            nuevo_temporizador = 0

    # -----------------------------------------------------------------
    # ESTADO 3: VERDE VERTICAL ACTIVO
    # -----------------------------------------------------------------
    elif estado_actual == 'V_VERDE':
        nuevo_ultimo_verde = 'V'
        
        # Verificar si ya pasaron todos los autos pintados de negro
        lote_vaciado = True
        for auto in autos_verticales:
            if auto.cruzo == False:
                if auto.color == COLOR_LOTE:
                    lote_vaciado = False
                    break
        
        if lote_vaciado == True:
            if sensor_h == True: 
                nuevo_objetivo = 'H_VERDE'
                for auto in autos_horizontales:
                    if auto.cruzo == False:
                        auto.color = COLOR_LOTE
                nuevo_estado = 'CAMBIANDO_AMARILLO' 
                nuevo_temporizador = 0
                
            elif sensor_v == True: 
                # Recalcula lote vertical si siguen llegando autos y no hay demanda horizontal
                for auto in autos_verticales:
                    if auto.cruzo == False:
                        auto.color = COLOR_LOTE
            else: 
                # Si no hay nadie en toda la intersección, vuelve a dormir
                nuevo_objetivo = 'TODO_ROJO'
                nuevo_estado = 'CAMBIANDO_AMARILLO' 
                nuevo_temporizador = 0

    # -----------------------------------------------------------------
    # ESTADO 4: VERDE HORIZONTAL ACTIVO
    # -----------------------------------------------------------------
    elif estado_actual == 'H_VERDE':
        nuevo_ultimo_verde = 'H'
        
        lote_vaciado = True
        for auto in autos_horizontales:
            if auto.cruzo == False:
                if auto.color == COLOR_LOTE:
                    lote_vaciado = False
                    break
        
        if lote_vaciado == True:
            if sensor_v == True: 
                nuevo_objetivo = 'V_VERDE'
                for auto in autos_verticales:
                    if auto.cruzo == False:
                        auto.color = COLOR_LOTE
                nuevo_estado = 'CAMBIANDO_AMARILLO' 
                nuevo_temporizador = 0
                
            elif sensor_h == True:
                for auto in autos_horizontales:
                    if auto.cruzo == False:
                        auto.color = COLOR_LOTE
            else:
                nuevo_objetivo = 'TODO_ROJO'
                nuevo_estado = 'CAMBIANDO_AMARILLO' 
                nuevo_temporizador = 0

    return nuevo_estado, nuevo_objetivo, nuevo_ultimo_verde, nuevo_temporizador