from configuracion import CUADROS_POR_SEGUNDO, FLUJO_SATURACION, SEGUNDOS_DECISION_MPC

# =====================================================================
# CONTROLADOR MPC2: PONDERACIÓN ADAPTATIVA POR ESCALONES
# =====================================================================
# La función resolver_mpc_adaptativo es la misma matemática que la del
# proyecto "Mpc 2" original. ejecutar_mpc2 es la envoltura que la
# adapta al esquema estado / estado_objetivo / temporizador compartido
# con los otros dos controladores, para que el módulo de ambulancias
# pueda interrumpirla igual que a las demás.

def resolver_mpc_adaptativo(autos_norte_actuales, autos_oeste_actuales, lambda_n, lambda_o, ultimo_fue_oeste, params, horizonte):
    mejor_costo = float('inf')
    mejor_accion = 0

    # Cada paso del horizonte representa un segundo simulado. En ese
    # segundo, el acceso en verde descarga a flujo de saturación y cada
    # acceso recibe los vehículos que le llegan según su tasa.
    duracion_paso = SEGUNDOS_DECISION_MPC
    tasa_cruce = FLUJO_SATURACION * duracion_paso

    llegadas_norte = lambda_n * CUADROS_POR_SEGUNDO * duracion_paso
    llegadas_oeste = lambda_o * CUADROS_POR_SEGUNDO * duracion_paso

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

            autos_n = max(0, autos_n + llegadas_norte - (verde_norte * tasa_cruce))
            autos_o = max(0, autos_o + llegadas_oeste - (verde_oeste * tasa_cruce))

            if luz_actual != luz_previa:
                cambio_de_luz = 1
            else:
                cambio_de_luz = 0

            costo_proyectado = costo_proyectado + ((autos_n**2 * peso_Q_n) + (autos_o**2 * peso_Q_o)) + (cambio_de_luz * peso_R)

            luz_previa = luz_actual

        if costo_proyectado < mejor_costo:
            mejor_costo = costo_proyectado
            mejor_accion = (combinacion & 1)

    if mejor_accion == 1:
        return 'O_VERDE', mejor_costo, peso_Q_n, peso_Q_o, peso_R
    else:
        return 'N_VERDE', mejor_costo, peso_Q_n, peso_Q_o, peso_R


def ejecutar_mpc2(estado, estado_objetivo, temporizador, cantidad_n, cantidad_o, lambda_n, lambda_o, mpc_params, horizonte, intervalo_decision, tiempo_amarillo, costo_actual, peso_qn, peso_qo, peso_r):
    # costo_actual, peso_qn, peso_qo y peso_r llegan con el último valor
    # calculado y solo se actualizan cuando el MPC vuelve a decidir; el
    # resto de los frames se devuelven sin cambios para que la
    # telemetría no parpadee a cero.
    nuevo_temporizador = temporizador + 1
    nuevo_estado = estado
    nuevo_objetivo = estado_objetivo

    if estado == 'N_VERDE' or estado == 'O_VERDE':
        if nuevo_temporizador >= intervalo_decision:
            if estado == 'O_VERDE':
                ultimo_fue_oeste = True
            else:
                ultimo_fue_oeste = False

            direccion_optima, costo_actual, peso_qn, peso_qo, peso_r = resolver_mpc_adaptativo(
                cantidad_n, cantidad_o, lambda_n, lambda_o, ultimo_fue_oeste, mpc_params, horizonte)

            if direccion_optima != estado:
                nuevo_estado = 'CAMBIANDO_AMARILLO'
                nuevo_objetivo = direccion_optima

            nuevo_temporizador = 0

    elif estado == 'CAMBIANDO_AMARILLO':
        if nuevo_temporizador >= tiempo_amarillo:
            nuevo_estado = estado_objetivo
            nuevo_objetivo = estado_objetivo
            nuevo_temporizador = 0

    return nuevo_estado, nuevo_objetivo, nuevo_temporizador, costo_actual, peso_qn, peso_qo, peso_r
