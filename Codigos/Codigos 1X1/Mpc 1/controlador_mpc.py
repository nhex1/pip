# =====================================================================
# ALGORITMO MPC (Model Predictive Control por Fuerza Bruta)
# =====================================================================

def resolver_mpc(autos_norte_actuales, autos_oeste_actuales, lambda_n, lambda_o, ultimo_fue_oeste, peso_Q_n, peso_Q_o, peso_R, horizonte=6):
    """
    Evalúa TODAS las combinaciones posibles de semáforos para los próximos 'horizonte' pasos.
    Devuelve la decisión óptima que minimice la cola de autos.
    """
    mejor_costo = float('inf')
    mejor_accion = 0 

    # Parámetros de proyección
    fotogramas_por_paso = 60 # Simulamos de a 1 segundo hacia el futuro
    tasa_cruce = fotogramas_por_paso / 70.0 # Cuántos autos logran cruzar por segundo
    
    # Cuántos autos estimamos que van a llegar por segundo en base a la inyección actual
    llegadas_norte = lambda_n * fotogramas_por_paso
    llegadas_oeste = lambda_o * fotogramas_por_paso


    # Calculamos cuántas combinaciones de luces existen para los próximos N pasos.
    # Si el horizonte es 6, hay 2^6 = 64 futuros posibles.
    total_combinaciones = 2 ** horizonte

    # Analizamos cada uno de los futuros posibles
    for combinacion in range(total_combinaciones):
        
        autos_n = autos_norte_actuales
        autos_o = autos_oeste_actuales
        costo_proyectado = 0
        if ultimo_fue_oeste == True:
            luz_previa = 1
        else:
            luz_previa = 0
            
        # Simulamos paso a paso dentro de este futuro específico
        for paso in range(horizonte):
            
            # Desplazamos los bits y miramos el último para saber qué hacer en este segundo
            luz_actual = (combinacion >> paso) & 1 
            
            # Convertimos ese 0 o 1 en variables claras
            if luz_actual == 0:
                verde_norte = 1
                verde_oeste = 0
            else:
                verde_norte = 0
                verde_oeste = 1

            # MATRIZ DE ESPACIO DE ESTADOS (Predecimos cuántos autos habrá)
            # Autos futuros = Autos actuales + Los que llegan - Los que logran cruzar
            autos_n = max(0, autos_n + llegadas_norte - (verde_norte * tasa_cruce))
            autos_o = max(0, autos_o + llegadas_oeste - (verde_oeste * tasa_cruce))

            if luz_actual != luz_previa:
                cambio_de_luz = 1
            else:
                cambio_de_luz = 0

            # FUNCIÓN DE COSTO J (Penalizamos las colas largas elevadas al cuadrado)
            costo_proyectado += (autos_n**2 * peso_Q_n) + (autos_o**2 * peso_Q_o) + (cambio_de_luz * peso_R)
            luz_previa = luz_actual

        # Si este futuro es mejor (tiene menor costo) que el que teníamos guardado, lo elegimos
        if costo_proyectado < mejor_costo:
            mejor_costo = costo_proyectado
            
            # Guardamos cuál era la PRIMERA acción de esta combinación ganadora
            mejor_accion = (combinacion & 1) 

    # Convertimos la decisión numérica de nuevo a texto para el simulador
    if mejor_accion == 1:
        return 'O_VERDE', mejor_costo
    else:
        return 'N_VERDE', mejor_costo