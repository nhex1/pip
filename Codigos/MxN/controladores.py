import configuracion

# =====================================================================
# CONTROLADOR ANTI-EMBOTELLAMIENTO (Por Colas)
# =====================================================================
def evaluar_costo_local(datos_nodo, fila_mia, columna_mia, matriz_X_v, matriz_X_h, tiempo_amarillo):
    datos_nodo['temporizador'] += 1
    estado_actual = datos_nodo['estado']
    tiempo = datos_nodo['temporizador']
    
    # Transiciones de seguridad (Amarillo obligatorio)
    if estado_actual == 'V_AMARILLO':
        if tiempo >= tiempo_amarillo:
            return {'estado': 'H_VERDE', 'temporizador': 0, 'E_v': 0, 'E_h': 0}
        return datos_nodo
        
    if estado_actual == 'H_AMARILLO':
        if tiempo >= tiempo_amarillo:
            return {'estado': 'V_VERDE', 'temporizador': 0, 'E_v': 0, 'E_h': 0}
        return datos_nodo

    if tiempo < 90: # Tiempo mínimo de verde (hardcodeado por seguridad)
        return datos_nodo

    # -----------------------------------------------------------------
    # CONTEO DE AUTOS EN COLA (por dirección)
    # -----------------------------------------------------------------
    N, M = matriz_X_v.shape

    # Cantidad de autos esperando en MI cuadra
    cola_v = matriz_X_v[fila_mia, columna_mia]
    cola_h = matriz_X_h[fila_mia, columna_mia]

    # -----------------------------------------------------------------
    # REGLA DE CALLE VACÍA: Si la calle con verde no tiene a nadie
    # esperando pero la otra sí, cambiar de inmediato para evitar
    # tiempos muertos
    # -----------------------------------------------------------------
    if estado_actual == 'V_VERDE' and cola_v == 0 and cola_h > 0:
        return {'estado': 'V_AMARILLO', 'temporizador': 0, 'E_v': 0, 'E_h': 0}
    if estado_actual == 'H_VERDE' and cola_h == 0 and cola_v > 0:
        return {'estado': 'H_AMARILLO', 'temporizador': 0, 'E_v': 0, 'E_h': 0}
    
    # -----------------------------------------------------------------
    # DETECCIÓN DE EMBOTELLAMIENTO (Backpressure)
    # Si mi cuadra está llena, sumo los autos de la cuadra de ATRÁS
    # porque esos autos están trabados por MI culpa
    # -----------------------------------------------------------------
    embotellamiento_v = 0
    embotellamiento_h = 0

    if fila_mia > 0 and cola_v >= configuracion.MAX_AUTOS_V:
        embotellamiento_v = matriz_X_v[fila_mia - 1, columna_mia]
        cola_v += embotellamiento_v
        
    if columna_mia > 0 and cola_h >= configuracion.MAX_AUTOS_H:
        embotellamiento_h = matriz_X_h[fila_mia, columna_mia - 1]
        cola_h += embotellamiento_h

    # -----------------------------------------------------------------
    # PREVENCIÓN DE VERDE EN EMBOTELLAMIENTO
    # Si la cuadra de ADELANTE está llena, no tiene sentido dar verde
    # porque los autos no tienen a dónde ir
    # -----------------------------------------------------------------
    if fila_mia < N - 1:
        if matriz_X_v[fila_mia + 1, columna_mia] >= configuracion.MAX_AUTOS_V:
            cola_v = -999

    if columna_mia < M - 1:
        if matriz_X_h[fila_mia, columna_mia + 1] >= configuracion.MAX_AUTOS_H:
            cola_h = -999

    datos_nodo['E_v'] = embotellamiento_v
    datos_nodo['E_h'] = embotellamiento_h

    penalidad_por_cambio = 2.0 

    # -----------------------------------------------------------------
    # TOMA DE DECISIONES
    # Cambia de fase solo si la otra dirección tiene significativamente
    # más autos esperando (diferencia > penalidad_por_cambio)
    # -----------------------------------------------------------------
    if estado_actual == 'V_VERDE':
        if cola_h > (cola_v + penalidad_por_cambio):
            return {'estado': 'V_AMARILLO', 'temporizador': 0, 'E_v': 0, 'E_h': 0}
            
    elif estado_actual == 'H_VERDE':
        if cola_v > (cola_h + penalidad_por_cambio):
            return {'estado': 'H_AMARILLO', 'temporizador': 0, 'E_v': 0, 'E_h': 0}
        
    # Timeout de seguridad: si pasaron 10 segundos sin cambiar, forzar cambio
    if tiempo > 600:
        if estado_actual == 'V_VERDE':
            return {'estado': 'V_AMARILLO', 'temporizador': 0, 'E_v': 0, 'E_h': 0}
        else:
            return {'estado': 'H_AMARILLO', 'temporizador': 0, 'E_v': 0, 'E_h': 0}

    return datos_nodo


# =====================================================================
# CONTROLADOR DE TIMERS FIJOS
# =====================================================================
def ejecutar_timer_fijo(datos_nodo, tiempo_verde_v, tiempo_verde_h, tiempo_amarillo):
    datos_nodo['temporizador'] += 1
    estado = datos_nodo['estado']
    tiempo = datos_nodo['temporizador']
    
    if estado == 'V_VERDE' and tiempo >= tiempo_verde_v: 
        return {'estado': 'V_AMARILLO', 'temporizador': 0, 'E_v': 0, 'E_h': 0}
    elif estado == 'V_AMARILLO' and tiempo >= tiempo_amarillo: 
        return {'estado': 'H_VERDE', 'temporizador': 0, 'E_v': 0, 'E_h': 0}
    elif estado == 'H_VERDE' and tiempo >= tiempo_verde_h: 
        return {'estado': 'H_AMARILLO', 'temporizador': 0, 'E_v': 0, 'E_h': 0}
    elif estado == 'H_AMARILLO' and tiempo >= tiempo_amarillo: 
        return {'estado': 'V_VERDE', 'temporizador': 0, 'E_v': 0, 'E_h': 0}
    
    return datos_nodo
