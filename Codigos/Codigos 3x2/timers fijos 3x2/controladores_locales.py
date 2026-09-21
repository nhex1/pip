# =====================================================================
# CONTROLADORES DE TIEMPO FIJO (Cada nodo es independiente)
# =====================================================================
# Los controladores reciben las matrices X por si en el futuro queremos
# que cambien los tiempos en base a la cantidad de autos.
# Por ahora, solo miran su propio reloj interno.

# --------------------------------------------------------
# CONTROLADOR SEMÁFORO 1 (Fila 0, Columna 0)
# --------------------------------------------------------
def controlador_nodo_0_0(datos_nodo, X_v, X_h):
    datos_nodo['temporizador'] += 1
    estado = datos_nodo['estado']
    tiempo = datos_nodo['temporizador']
    
    if estado == 'V_VERDE' and tiempo >= 300: 
        return {'estado': 'V_AMARILLO', 'temporizador': 0}
    elif estado == 'V_AMARILLO' and tiempo >= 60: 
        return {'estado': 'H_VERDE', 'temporizador': 0}
    elif estado == 'H_VERDE' and tiempo >= 240: 
        return {'estado': 'H_AMARILLO', 'temporizador': 0}
    elif estado == 'H_AMARILLO' and tiempo >= 60: 
        return {'estado': 'V_VERDE', 'temporizador': 0}
    
    return datos_nodo

# --------------------------------------------------------
# CONTROLADOR SEMÁFORO 2 (Fila 0, Columna 1)
# --------------------------------------------------------
def controlador_nodo_0_1(datos_nodo, X_v, X_h):
    datos_nodo['temporizador'] += 1
    estado = datos_nodo['estado']
    tiempo = datos_nodo['temporizador']
    
    if estado == 'V_VERDE' and tiempo >= 500: 
        return {'estado': 'V_AMARILLO', 'temporizador': 0}
    elif estado == 'V_AMARILLO' and tiempo >= 60: 
        return {'estado': 'H_VERDE', 'temporizador': 0}
    elif estado == 'H_VERDE' and tiempo >= 150: 
        return {'estado': 'H_AMARILLO', 'temporizador': 0}
    elif estado == 'H_AMARILLO' and tiempo >= 60: 
        return {'estado': 'V_VERDE', 'temporizador': 0}
    
    return datos_nodo

# --------------------------------------------------------
# CONTROLADOR SEMÁFORO 3 (Fila 0, Columna 2)
# --------------------------------------------------------
def controlador_nodo_0_2(datos_nodo, X_v, X_h):
    datos_nodo['temporizador'] += 1
    estado = datos_nodo['estado']
    tiempo = datos_nodo['temporizador']
    
    if estado == 'V_VERDE' and tiempo >= 150: 
        return {'estado': 'V_AMARILLO', 'temporizador': 0}
    elif estado == 'V_AMARILLO' and tiempo >= 60: 
        return {'estado': 'H_VERDE', 'temporizador': 0}
    elif estado == 'H_VERDE' and tiempo >= 150: 
        return {'estado': 'H_AMARILLO', 'temporizador': 0}
    elif estado == 'H_AMARILLO' and tiempo >= 60: 
        return {'estado': 'V_VERDE', 'temporizador': 0}
    
    return datos_nodo

# --------------------------------------------------------
# CONTROLADOR SEMÁFORO 4 (Fila 1, Columna 0)
# --------------------------------------------------------
def controlador_nodo_1_0(datos_nodo, X_v, X_h):
    datos_nodo['temporizador'] += 1
    estado = datos_nodo['estado']
    tiempo = datos_nodo['temporizador']
    
    if estado == 'V_VERDE' and tiempo >= 150: 
        return {'estado': 'V_AMARILLO', 'temporizador': 0}
    elif estado == 'V_AMARILLO' and tiempo >= 60: 
        return {'estado': 'H_VERDE', 'temporizador': 0}
    elif estado == 'H_VERDE' and tiempo >= 450: 
        return {'estado': 'H_AMARILLO', 'temporizador': 0}
    elif estado == 'H_AMARILLO' and tiempo >= 60: 
        return {'estado': 'V_VERDE', 'temporizador': 0}
    
    return datos_nodo

# --------------------------------------------------------
# CONTROLADOR SEMÁFORO 5 (Fila 1, Columna 1)
# --------------------------------------------------------
def controlador_nodo_1_1(datos_nodo, X_v, X_h):
    datos_nodo['temporizador'] += 1
    estado = datos_nodo['estado']
    tiempo = datos_nodo['temporizador']
    
    if estado == 'V_VERDE' and tiempo >= 250: 
        return {'estado': 'V_AMARILLO', 'temporizador': 0}
    elif estado == 'V_AMARILLO' and tiempo >= 60: 
        return {'estado': 'H_VERDE', 'temporizador': 0}
    elif estado == 'H_VERDE' and tiempo >= 250: 
        return {'estado': 'H_AMARILLO', 'temporizador': 0}
    elif estado == 'H_AMARILLO' and tiempo >= 60: 
        return {'estado': 'V_VERDE', 'temporizador': 0}
    
    return datos_nodo

# --------------------------------------------------------
# CONTROLADOR SEMÁFORO 6 (Fila 1, Columna 2)
# --------------------------------------------------------
def controlador_nodo_1_2(datos_nodo, X_v, X_h):
    datos_nodo['temporizador'] += 1
    estado = datos_nodo['estado']
    tiempo = datos_nodo['temporizador']
    
    if estado == 'V_VERDE' and tiempo >= 400: 
        return {'estado': 'V_AMARILLO', 'temporizador': 0}
    elif estado == 'V_AMARILLO' and tiempo >= 60: 
        return {'estado': 'H_VERDE', 'temporizador': 0}
    elif estado == 'H_VERDE' and tiempo >= 400: 
        return {'estado': 'H_AMARILLO', 'temporizador': 0}
    elif estado == 'H_AMARILLO' and tiempo >= 60: 
        return {'estado': 'V_VERDE', 'temporizador': 0}
    
    return datos_nodo