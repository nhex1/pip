# =====================================================================
# ALGORITMO MPC CON PONDERACIÓN DISCRETA (ESCALONES / UMBRALES)
# =====================================================================

def resolver_mpc_adaptativo(autos_norte_actuales, autos_oeste_actuales, lambda_n, lambda_o, ultimo_fue_oeste, params, horizonte=6):
    mejor_costo = float('inf')
    mejor_accion = 0 

    fotogramas_por_paso = 60 
    tasa_cruce = fotogramas_por_paso / 70.0 
    
    llegadas_norte = lambda_n * fotogramas_por_paso
    llegadas_oeste = lambda_o * fotogramas_por_paso

    # -----------------------------------------------------------------
    # CÁLCULO DE PESOS POR ESCALONES
    # -----------------------------------------------------------------
    trafico_total = autos_norte_actuales + autos_oeste_actuales

    if trafico_total < params['umbral_x']:
        peso_Q_n = params['Q_N_1']
        peso_Q_o = params['Q_O_1']
        peso_R = params['R_1']
    elif trafico_total < params['umbral_y']:
        peso_Q_n = params['Q_N_2']
        peso_Q_o = params['Q_O_2']
        peso_R = params['R_2']
    else:
        peso_Q_n = params['Q_N_3']
        peso_Q_o = params['Q_O_3']
        peso_R = params['R_3']

    # -----------------------------------------------------------------
    # EVALUACIÓN DE FUTUROS POSIBLES
    # -----------------------------------------------------------------
    total_combinaciones = 2 ** horizonte

    for combinacion in range(total_combinaciones):
        autos_n = autos_norte_actuales
        autos_o = autos_oeste_actuales
        costo_proyectado = 0
        
        if ultimo_fue_oeste == True:
            luz_previa = 1
        else:
            luz_previa = 0
        
        for paso in range(horizonte):
            luz_actual = (combinacion >> paso) & 1 
            
            if luz_actual == 0:
                verde_norte = 1
                verde_oeste = 0
            else:
                verde_norte = 0
                verde_oeste = 1

            # Proyección del tráfico
            autos_n = max(0, autos_n + llegadas_norte - (verde_norte * tasa_cruce))
            autos_o = max(0, autos_o + llegadas_oeste - (verde_oeste * tasa_cruce))

            # Penalización por cambio de estado
            if luz_actual != luz_previa:
                cambio_de_luz = 1
            else:
                cambio_de_luz = 0
                
            costo_proyectado += ((autos_n**2 * peso_Q_n) + (autos_o**2 * peso_Q_o)) + (cambio_de_luz * peso_R)
            
            luz_previa = luz_actual

        if costo_proyectado < mejor_costo:
            mejor_costo = costo_proyectado
            mejor_accion = (combinacion & 1) 

    if mejor_accion == 1:
        return 'O_VERDE', mejor_costo, peso_Q_n, peso_Q_o, peso_R
    else:
        return 'N_VERDE', mejor_costo, peso_Q_n, peso_Q_o, peso_R