from configuracion import CUADROS_POR_SEGUNDO, FLUJO_SATURACION, SEGUNDOS_DECISION_MPC

# =====================================================================
# CONTROLADOR MPC: PONDERACIÓN FIJA
# =====================================================================
# Control predictivo basado en modelo con pesos constantes. Es la
# versión sin la mejora de sintonía: los pesos Q y R los fija el
# usuario una vez y no cambian durante la corrida, a diferencia de
# controlador_mpc2.py, que los conmuta por umbrales según el nivel de
# demanda.
#
# El procedimiento es el mismo en los dos: se proyecta la evolución de
# las colas sobre un horizonte de varios pasos para cada una de las
# secuencias de luz posibles, se le asigna un costo a cada secuencia y
# se aplica solamente la primera acción de la mejor, porque en el
# intervalo siguiente el cálculo se repite sobre el estado nuevo.


def resolver_mpc(autos_norte_actuales, autos_oeste_actuales, lambda_n, lambda_o,
                 ultimo_fue_oeste, peso_Q_n, peso_Q_o, peso_R, horizonte):
    mejor_costo = float('inf')
    mejor_accion = 0

    # Cada paso del horizonte representa un segundo simulado. En ese
    # segundo, el acceso en verde descarga a flujo de saturación y cada
    # acceso recibe los vehículos que le llegan según su tasa.
    duracion_paso = SEGUNDOS_DECISION_MPC
    tasa_cruce = FLUJO_SATURACION * duracion_paso

    llegadas_norte = lambda_n * CUADROS_POR_SEGUNDO * duracion_paso
    llegadas_oeste = lambda_o * CUADROS_POR_SEGUNDO * duracion_paso

    # Con dos luces posibles por paso, un horizonte de N pasos deja
    # 2^N secuencias distintas. Se las recorre a todas.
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
            # El bit número "paso" de la combinación dice qué luz va en
            # ese paso: 0 es verde norte y 1 es verde oeste.
            luz_actual = (combinacion >> paso) & 1

            if luz_actual == 0:
                verde_norte = 1
                verde_oeste = 0
            else:
                verde_norte = 0
                verde_oeste = 1

            # Modelo de colas: cola nueva = cola actual + lo que llega
            # - lo que alcanza a cruzar con la luz de ese paso.
            autos_n = max(0, autos_n + llegadas_norte - (verde_norte * tasa_cruce))
            autos_o = max(0, autos_o + llegadas_oeste - (verde_oeste * tasa_cruce))

            if luz_actual != luz_previa:
                cambio_de_luz = 1
            else:
                cambio_de_luz = 0

            costo_proyectado = costo_proyectado + ((autos_n ** 2 * peso_Q_n) + (autos_o ** 2 * peso_Q_o)) + (cambio_de_luz * peso_R)

            luz_previa = luz_actual

        if costo_proyectado < mejor_costo:
            mejor_costo = costo_proyectado
            mejor_accion = (combinacion & 1)

    if mejor_accion == 1:
        return 'O_VERDE', mejor_costo
    return 'N_VERDE', mejor_costo


def ejecutar_mpc(estado, estado_objetivo, temporizador, cantidad_n, cantidad_o,
                 lambda_n, lambda_o, pesos, horizonte, intervalo_decision,
                 tiempo_amarillo, costo_actual):
    """
    Envoltura que adapta el MPC al esquema estado / estado_objetivo /
    temporizador compartido con los demás controladores, para que el
    módulo de prioridad pueda interrumpirlo igual que a ellos.

    costo_actual llega con el último valor calculado y solo se
    actualiza cuando el MPC vuelve a decidir; el resto de los cuadros
    se devuelve sin cambios para que la telemetría no parpadee.
    """
    nuevo_temporizador = temporizador + 1
    nuevo_estado = estado
    nuevo_objetivo = estado_objetivo

    if estado == 'N_VERDE' or estado == 'O_VERDE':
        if nuevo_temporizador >= intervalo_decision:
            if estado == 'O_VERDE':
                ultimo_fue_oeste = True
            else:
                ultimo_fue_oeste = False

            direccion_optima, costo_actual = resolver_mpc(
                cantidad_n, cantidad_o, lambda_n, lambda_o, ultimo_fue_oeste,
                pesos['Q_N'], pesos['Q_O'], pesos['R'], horizonte)

            if direccion_optima != estado:
                nuevo_estado = 'CAMBIANDO_AMARILLO'
                nuevo_objetivo = direccion_optima

            nuevo_temporizador = 0

    elif estado == 'CAMBIANDO_AMARILLO':
        if nuevo_temporizador >= tiempo_amarillo:
            nuevo_estado = estado_objetivo
            nuevo_objetivo = estado_objetivo
            nuevo_temporizador = 0

    return nuevo_estado, nuevo_objetivo, nuevo_temporizador, costo_actual
