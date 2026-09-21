from configuracion import MAX_AUTOS_POR_CUADRA

# =====================================================================
# Algoritmo por Semáforo antiembotellamiento
# =====================================================================

def evaluar_costo_local(datos_nodo, fila_mia, columna_mia, matriz_X_v, matriz_X_h):
    datos_nodo['temporizador'] += 1
    estado_actual = datos_nodo['estado']
    tiempo = datos_nodo['temporizador']
    
    # 1. Transiciones de seguridad
    if estado_actual == 'V_AMARILLO':
        if tiempo >= 60:
            return {'estado': 'H_VERDE', 'temporizador': 0, 'E_v': 0, 'E_h': 0}
        return datos_nodo
        
    if estado_actual == 'H_AMARILLO':
        if tiempo >= 60:
            return {'estado': 'V_VERDE', 'temporizador': 0, 'E_v': 0, 'E_h': 0}
        return datos_nodo

    # -----------------------------------------------------------------
    # CONTEO DE AUTOS EN COLA Y DETECCIÓN DE EMBOTELLAMIENTO
    # (Se calcula SIEMPRE para que la telemetría muestre datos reales)
    # -----------------------------------------------------------------
    embotellamiento_v = 0
    embotellamiento_h = 0

    cola_v = matriz_X_v[fila_mia, columna_mia]
    if fila_mia == 1 and cola_v >= MAX_AUTOS_POR_CUADRA:
        embotellamiento_v = matriz_X_v[0, columna_mia]
        cola_v += embotellamiento_v

    cola_h = matriz_X_h[fila_mia, columna_mia]
    if columna_mia > 0 and cola_h >= MAX_AUTOS_POR_CUADRA:
        embotellamiento_h = matriz_X_h[fila_mia, columna_mia - 1]
        cola_h += embotellamiento_h

    # -----------------------------------------------------------------
    # PREVENCIÓN DE VERDE EN EMBOTELLAMIENTO
    # Si la cuadra de ADELANTE está llena, no tiene sentido dar verde
    # porque los autos no tienen a dónde ir
    # -----------------------------------------------------------------
    N = len(matriz_X_v)
    M = len(matriz_X_h[0])

    if fila_mia < N - 1:
        if matriz_X_v[fila_mia + 1, columna_mia] >= MAX_AUTOS_POR_CUADRA:
            cola_v = -999

    if columna_mia < M - 1:
        if matriz_X_h[fila_mia, columna_mia + 1] >= MAX_AUTOS_POR_CUADRA:
            cola_h = -999

    # Actualizamos el registro interno del nodo para la telemetría visual
    datos_nodo['E_v'] = embotellamiento_v
    datos_nodo['E_h'] = embotellamiento_h

    # Tiempo mínimo de verde antes de tomar decisiones
    if tiempo < 90:
        return datos_nodo

    # -----------------------------------------------------------------
    # REGLA DE CALLE VACÍA
    # -----------------------------------------------------------------
    if estado_actual == 'V_VERDE' and cola_v == 0 and cola_h > 0:
        return {'estado': 'V_AMARILLO', 'temporizador': 0, 'E_v': 0, 'E_h': 0}
    if estado_actual == 'H_VERDE' and cola_h == 0 and cola_v > 0:
        return {'estado': 'H_AMARILLO', 'temporizador': 0, 'E_v': 0, 'E_h': 0}

    # -----------------------------------------------------------------
    # TOMA DE DECISIONES
    # -----------------------------------------------------------------
    penalidad_por_cambio = 2.0 

    if estado_actual == 'V_VERDE':
        if cola_h > (cola_v + penalidad_por_cambio):
            return {'estado': 'V_AMARILLO', 'temporizador': 0, 'E_v': 0, 'E_h': 0}
            
    elif estado_actual == 'H_VERDE':
        if cola_v > (cola_h + penalidad_por_cambio):
            return {'estado': 'H_AMARILLO', 'temporizador': 0, 'E_v': 0, 'E_h': 0}
        
    if tiempo > 600:
        if estado_actual == 'V_VERDE':
            return {'estado': 'V_AMARILLO', 'temporizador': 0, 'E_v': 0, 'E_h': 0}
        else:
            return {'estado': 'H_AMARILLO', 'temporizador': 0, 'E_v': 0, 'E_h': 0}

    return datos_nodo