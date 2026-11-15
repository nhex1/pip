from controlador_timers_fijos import ejecutar_timer_fijo
from controlador_webster import ejecutar_webster
from controlador_heuristico import actualizar_maquina_estados
from controlador_mpc import ejecutar_mpc
from controlador_mpc2 import ejecutar_mpc2
from controlador_ambulancia import gestionar_ambulancias

# Las dos variantes del heurístico: la única diferencia es la condición
# de justicia, que se le pasa al mismo módulo como una bandera.
HEURISTICO_CON_JUSTICIA = 'Heuristico'
HEURISTICO_SIN_JUSTICIA = 'Heuristico sin justicia'
HEURISTICOS = (HEURISTICO_CON_JUSTICIA, HEURISTICO_SIN_JUSTICIA)

# =====================================================================
# UN PASO DEL LAZO DE CONTROL
# =====================================================================
# Este módulo concentra la decisión del semáforo en un solo lugar, y lo
# usan tanto la simulación con ventana como la headless. De esa manera
# las dos corren exactamente la misma lógica y los números que entrega
# una coinciden con los de la otra.
#
# El orden es siempre el mismo: primero se consulta el módulo de
# prioridad y, solo si no hay ninguna emergencia en curso, decide el
# controlador elegido.


def crear_estado_de_control(controlador):
    """Arma el diccionario con todo lo que el lazo de control recuerda entre cuadros."""
    if controlador in HEURISTICOS:
        estado_inicial = 'TODO_ROJO'
    else:
        estado_inicial = 'N_VERDE'

    return {
        'estado': estado_inicial,
        'objetivo': estado_inicial,
        'temporizador': 0,
        'ultimo_verde': 'N',          # solo lo usa el heurístico
        'costo': 0.0,                 # solo lo usan los MPC
        'peso_qn': 1.0,
        'peso_qo': 1.0,
        'peso_r': 0.1,
        'plan_webster': None,         # solo lo usa Webster
        'modo_ambulancia': False,
        'direccion_ambulancia': 'N',
    }


def avanzar_un_cuadro(ctx, controlador, lecturas, parametros):
    """
    Avanza un cuadro el lazo de control. Modifica ctx y devuelve las
    líneas de telemetría propias del controlador en uso.
    """
    tiempo_amarillo = parametros['tiempo_amarillo']

    # -----------------------------------------------------------------
    # 1. MÓDULO DE PRIORIDAD
    # -----------------------------------------------------------------
    # Si la prioridad está desactivada, el módulo ni se consulta y el
    # controlador trabaja sin interrupciones.
    if parametros['con_ambulancias'] == True:
        (ctx['estado'], ctx['objetivo'], ctx['temporizador'],
         ctx['modo_ambulancia'], ctx['direccion_ambulancia']) = gestionar_ambulancias(
            ctx['estado'], ctx['objetivo'], ctx['temporizador'],
            ctx['modo_ambulancia'], ctx['direccion_ambulancia'],
            lecturas['hay_ambulancia_n'], lecturas['hay_ambulancia_o'], tiempo_amarillo)
    else:
        ctx['modo_ambulancia'] = False

    lineas_extra = []

    # -----------------------------------------------------------------
    # 2. CONTROLADOR ELEGIDO (solo si no hay emergencia en curso)
    # -----------------------------------------------------------------
    if ctx['modo_ambulancia'] == False:

        if controlador == 'Timers Fijos':
            ctx['estado'], ctx['objetivo'], ctx['temporizador'] = ejecutar_timer_fijo(
                ctx['estado'], ctx['objetivo'], ctx['temporizador'],
                parametros['verde_n'], parametros['verde_o'], tiempo_amarillo)

        elif controlador == 'Webster':
            ctx['estado'], ctx['objetivo'], ctx['temporizador'], ctx['plan_webster'] = ejecutar_webster(
                ctx['estado'], ctx['objetivo'], ctx['temporizador'],
                parametros['lambda_n'], parametros['lambda_o'],
                tiempo_amarillo, ctx['plan_webster'])

        elif controlador in HEURISTICOS:
            ctx['estado'], ctx['objetivo'], ctx['ultimo_verde'], ctx['temporizador'] = actualizar_maquina_estados(
                ctx['estado'], ctx['objetivo'], ctx['ultimo_verde'], ctx['temporizador'],
                lecturas['sensor_n'], lecturas['sensor_o'],
                lecturas['cantidad_n'], lecturas['cantidad_o'],
                lecturas['autos_n'], lecturas['autos_o'], tiempo_amarillo,
                controlador == HEURISTICO_CON_JUSTICIA)

        elif controlador == 'MPC':
            ctx['estado'], ctx['objetivo'], ctx['temporizador'], ctx['costo'] = ejecutar_mpc(
                ctx['estado'], ctx['objetivo'], ctx['temporizador'],
                lecturas['cantidad_n'], lecturas['cantidad_o'],
                parametros['lambda_n'], parametros['lambda_o'],
                parametros['mpc_pesos'], parametros['horizonte'],
                parametros['intervalo_mpc'], tiempo_amarillo, ctx['costo'])

        elif controlador == 'MPC2':
            (ctx['estado'], ctx['objetivo'], ctx['temporizador'], ctx['costo'],
             ctx['peso_qn'], ctx['peso_qo'], ctx['peso_r']) = ejecutar_mpc2(
                ctx['estado'], ctx['objetivo'], ctx['temporizador'],
                lecturas['cantidad_n'], lecturas['cantidad_o'],
                parametros['lambda_n'], parametros['lambda_o'],
                parametros['mpc_params'], parametros['horizonte'],
                parametros['intervalo_mpc'], tiempo_amarillo,
                ctx['costo'], ctx['peso_qn'], ctx['peso_qo'], ctx['peso_r'])

    # -----------------------------------------------------------------
    # 3. TELEMETRÍA PROPIA DE CADA CONTROLADOR
    # -----------------------------------------------------------------
    if controlador == 'Webster':
        plan = ctx['plan_webster']
        if plan is not None:
            lineas_extra.append("--- WEBSTER ---")
            lineas_extra.append(f"Y total: {plan['y_total']:.2f}" + ("  (saturado)" if plan['saturado'] else ""))
            lineas_extra.append(f"Ciclo: {plan['ciclo_segundos']:.1f} s")
            lineas_extra.append(f"Verde N: {plan['verde_n_segundos']:.1f} s | O: {plan['verde_o_segundos']:.1f} s")

    elif controlador == 'MPC':
        lineas_extra.append(f"--- MPC (Np: {parametros['horizonte']}) ---")
        pesos = parametros['mpc_pesos']
        lineas_extra.append(f"Peso QN: {pesos['Q_N']:.2f} | Peso QO: {pesos['Q_O']:.2f}")
        lineas_extra.append(f"Peso R (Cambio): {pesos['R']:.2f}")
        lineas_extra.append(f"Costo Proyectado (J): {ctx['costo']:.2f}")

    elif controlador == 'MPC2':
        lineas_extra.append(f"--- MPC2 (Np: {parametros['horizonte']}) ---")
        lineas_extra.append(f"Peso QN: {ctx['peso_qn']:.2f} | Peso QO: {ctx['peso_qo']:.2f}")
        lineas_extra.append(f"Peso R (Cambio): {ctx['peso_r']:.2f}")
        lineas_extra.append(f"Costo Proyectado (J): {ctx['costo']:.2f}")

    elif controlador in HEURISTICOS:
        texto_n = "DETECTANDO" if lecturas['sensor_n'] == True else "Libre"
        texto_o = "DETECTANDO" if lecturas['sensor_o'] == True else "Libre"
        if controlador == HEURISTICO_CON_JUSTICIA:
            lineas_extra.append("--- HEURISTICO (con justicia) ---")
        else:
            lineas_extra.append("--- HEURISTICO (sin justicia) ---")
        lineas_extra.append("--- SENSORES (Espiras) ---")
        lineas_extra.append(f"Sensor Norte: {texto_n}")
        lineas_extra.append(f"Sensor Oeste: {texto_o}")

    return lineas_extra


# =====================================================================
# LECTURA DEL ESTADO DE LA INTERSECCIÓN
# =====================================================================
from configuracion import CENTRO_X, CENTRO_Y, ANCHO_CALLE, TAMANIO_AUTO, DISTANCIA_SEGURA

LINEA_FRENO_N = CENTRO_Y - ANCHO_CALLE // 2 - TAMANIO_AUTO[1]
LINEA_FRENO_O = CENTRO_X - ANCHO_CALLE // 2 - TAMANIO_AUTO[1]


def leer_estado(autos):
    """
    Arma, a partir de la lista de vehículos, todo lo que los
    controladores necesitan saber de la intersección: las colas de cada
    acceso, los sensores de espira y la presencia de ambulancias.
    """
    autos_n = []
    autos_o = []
    for auto in autos:
        if auto.direccion == 'N':
            autos_n.append(auto)
        else:
            autos_o.append(auto)

    cantidad_n = 0
    sensor_n = False
    hay_ambulancia_n = False
    for auto in autos_n:
        if auto.cruzo == False:
            cantidad_n = cantidad_n + 1
            if auto.y >= LINEA_FRENO_N - DISTANCIA_SEGURA - 5:
                sensor_n = True
            if auto.es_ambulancia == True:
                hay_ambulancia_n = True

    cantidad_o = 0
    sensor_o = False
    hay_ambulancia_o = False
    for auto in autos_o:
        if auto.cruzo == False:
            cantidad_o = cantidad_o + 1
            if auto.x >= LINEA_FRENO_O - DISTANCIA_SEGURA - 5:
                sensor_o = True
            if auto.es_ambulancia == True:
                hay_ambulancia_o = True

    return {
        'autos_n': autos_n,
        'autos_o': autos_o,
        'cantidad_n': cantidad_n,
        'cantidad_o': cantidad_o,
        'sensor_n': sensor_n,
        'sensor_o': sensor_o,
        'hay_ambulancia_n': hay_ambulancia_n,
        'hay_ambulancia_o': hay_ambulancia_o,
    }
