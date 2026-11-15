import json
import os
import statistics

from configuracion import (CUADROS_POR_SEGUNDO, FLUJO_SATURACION_POR_HORA,
                           INTERVALO_DECISION_MPC, UMBRAL_X_MPC2, UMBRAL_Y_MPC2,
                           VEHICULOS_EN_EL_ACCESO, tasa_por_cuadro)
from simulacion_headless import ejecutar_simulacion_headless
from vehiculo import configurar_frenado

# =====================================================================
# COMPARACIÓN DE LOS CONTROLADORES
# =====================================================================
# Corre todos los controladores sobre la misma secuencia de arribos y
# deja los promedios en una tabla. Cada combinación de controlador,
# nivel de tráfico y semilla es una corrida headless de un minuto, y
# todos los controladores ven exactamente la misma secuencia porque la
# semilla se fija antes de generar los arribos.
#
# La prioridad por ambulancia se deja apagada: el módulo de emergencia
# es el mismo para todos y pisa la decisión de cualquier controlador,
# así que encenderlo le agregaría a todos la misma perturbación y solo
# subiría la dispersión. Lo que se compara acá es la decisión del
# semáforo en tráfico corriente.

# ---------------------------------------------------------------------
# CONFIGURACIÓN DEL ENSAYO
# ---------------------------------------------------------------------
NOMBRE_DEL_ENSAYO = "controladores"

SEMILLAS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]

# Duración de cada corrida. Tiene que alcanzar para varios ciclos del
# plan más largo: con la intersección cerca de su capacidad, Webster
# calcula un ciclo de más de un minuto y medio, así que una corrida de
# un minuto no le llega a dar verde a los dos accesos y la medición no
# significa nada. Con veinte minutos entran diez ciclos del plan más
# largo.
MINUTOS_POR_CORRIDA = 20

# Los dos primeros minutos no se miden. La calle arranca vacía y el
# semáforo arranca en el estado inicial de cada controlador, así que
# los primeros vehículos encuentran condiciones que no se repiten en
# el resto de la corrida.
MINUTOS_DE_CALENTAMIENTO = 2

SEGUNDOS_AMARILLO = 2
CON_AMBULANCIAS = False

# El ensayo se corre siempre con frenado instantáneo, que es el modelo
# simplificado del simulador. El frenado con desaceleración limitada es
# una opción del lanzador y no entra en la comparación.
FRENADO_LIMITADO = False

# Plan de tiempos fijos de referencia: reparto simétrico, sin mirar la
# demanda. Es el punto de partida contra el que se miden los demás.
VERDE_FIJO_N_S = 4
VERDE_FIJO_O_S = 4

HORIZONTE_MPC = 6
PESOS_MPC = {'Q_N': 1.0, 'Q_O': 1.0, 'R': 0.1}

# Los umbrales del MPC2 salen de la capacidad del acceso, no de valores
# elegidos a mano (ver configuracion.py).
#
# Los pesos salen de un barrido sobre el propio simulador. En la decision
# del MPC actua solamente el cociente R / Q: escalar Q_N y Q_O por el mismo
# numero es identico a dividir R por ese numero. Por eso Q queda en 1 en los
# tres intervalos, que es una normalizacion y no una perdida de generalidad,
# y todo el ajuste lo lleva R. Q_N distinto de Q_O seria otra cosa: priorizar
# un acceso sobre el otro.
#
# El barrido de R con pesos fijos mostro que el valor optimo crece con la
# demanda, 3 cuando sobra capacidad y 100 en saturacion, y que ningun valor
# fijo sirve para todo el rango. Eso es exactamente lo que el MPC2 resuelve
# con sus tres intervalos, asi que cada intervalo se carga con el R que gano
# el barrido en el nivel de demanda que le corresponde.
PARAMETROS_MPC2 = {
    'umbral_x': UMBRAL_X_MPC2,
    'umbral_y': UMBRAL_Y_MPC2,
    'Q_N_1': 1.0, 'Q_O_1': 1.0, 'R_1': 3.0,
    'Q_N_2': 1.0, 'Q_O_2': 1.0, 'R_2': 50.0,
    'Q_N_3': 1.0, 'Q_O_3': 1.0, 'R_3': 100.0,
}

# Niveles de tráfico, en vehículos por hora por acceso, repartidos
# siempre 60 / 40 entre los dos accesos para que la comparación no
# cambie de reparto junto con el volumen.
#
# El flujo de saturación de un acceso es de 1701 veh/h, pero los dos
# accesos se reparten la misma intersección y cada cambio de fase
# cuesta el amarillo más el arranque de la cola, así que la capacidad
# del conjunto es bastante menor. Midiéndola sobre el propio simulador,
# la intersección deja de dar abasto alrededor de los 1260 veh/h
# sumando los dos accesos. Los tres primeros niveles quedan por debajo
# de ese techo y el cuarto lo pasa a propósito.
#
# En el nivel saturado la demora promedio no se puede comparar entre
# controladores, porque la cola nunca se estabiliza y el promedio
# depende de cuánto dure la corrida. Lo que se lee ahí es el flujo que
# cada controlador logra despachar.
NIVELES_DE_TRAFICO = [
    {'nombre': "Bajo",     'demanda_n': 300.0, 'demanda_o': 200.0},
    {'nombre': "Medio",    'demanda_n': 500.0, 'demanda_o': 350.0},
    {'nombre': "Alto",     'demanda_n': 700.0, 'demanda_o': 450.0},
    {'nombre': "Saturado", 'demanda_n': 870.0, 'demanda_o': 580.0},
]

CONTROLADORES = ["Timers Fijos", "Webster", "Heuristico",
                 "Heuristico sin justicia", "MPC", "MPC2"]

CARPETA_RESULTADOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resultados")


# ---------------------------------------------------------------------
# UNA CORRIDA
# ---------------------------------------------------------------------
def armar_parametros(nivel):
    return {
        'tiempo_amarillo': int(round(SEGUNDOS_AMARILLO * CUADROS_POR_SEGUNDO)),
        'verde_n': int(round(VERDE_FIJO_N_S * CUADROS_POR_SEGUNDO)),
        'verde_o': int(round(VERDE_FIJO_O_S * CUADROS_POR_SEGUNDO)),
        'horizonte': HORIZONTE_MPC,
        'mpc_pesos': PESOS_MPC,
        'mpc_params': PARAMETROS_MPC2,
        'intervalo_mpc': INTERVALO_DECISION_MPC,
        'lambda_n': tasa_por_cuadro(nivel['demanda_n']),
        'lambda_o': tasa_por_cuadro(nivel['demanda_o']),
        'lambda_amb_n': 0.0,
        'lambda_amb_o': 0.0,
        'con_ambulancias': CON_AMBULANCIAS,
    }


def promediar(corridas, clave):
    valores = []
    for corrida in corridas:
        valores.append(corrida[clave])
    return statistics.mean(valores)


def desviacion(corridas, clave):
    valores = []
    for corrida in corridas:
        valores.append(corrida[clave])
    if len(valores) < 2:
        return 0.0
    return statistics.stdev(valores)


# ---------------------------------------------------------------------
# BARRIDO
# ---------------------------------------------------------------------
def main():
    configurar_frenado(FRENADO_LIMITADO)

    frames = int(MINUTOS_POR_CORRIDA * 60 * CUADROS_POR_SEGUNDO)
    frames_calentamiento = int(MINUTOS_DE_CALENTAMIENTO * 60 * CUADROS_POR_SEGUNDO)
    total_corridas = len(NIVELES_DE_TRAFICO) * len(CONTROLADORES) * len(SEMILLAS)

    print("=" * 78)
    print(" COMPARACION DE CONTROLADORES ".center(78, "="))
    print("=" * 78)
    print(f"  Flujo de saturacion del acceso : {FLUJO_SATURACION_POR_HORA:.0f} veh/h")
    print(f"  Capacidad de un acceso         : {VEHICULOS_EN_EL_ACCESO} vehiculos detenidos")
    print(f"  Umbrales del MPC2              : {UMBRAL_X_MPC2} y {UMBRAL_Y_MPC2} vehiculos")
    print(f"  Amarillo                       : {SEGUNDOS_AMARILLO} s")
    print(f"  Prioridad por ambulancia       : {'si' if CON_AMBULANCIAS else 'no'}")
    print(f"  Frenado                        : {'limitado' if FRENADO_LIMITADO else 'instantaneo'}")
    print(f"  Corridas                       : {total_corridas} de {MINUTOS_POR_CORRIDA} min")
    print(f"  Calentamiento descartado       : {MINUTOS_DE_CALENTAMIENTO} min por corrida")
    print(f"  Semillas                       : {len(SEMILLAS)} por combinacion")
    print()

    salida = {
        'flujo_saturacion_por_hora': FLUJO_SATURACION_POR_HORA,
        'vehiculos_en_el_acceso': VEHICULOS_EN_EL_ACCESO,
        'umbral_x_mpc2': UMBRAL_X_MPC2,
        'umbral_y_mpc2': UMBRAL_Y_MPC2,
        'segundos_amarillo': SEGUNDOS_AMARILLO,
        'verde_fijo_n_s': VERDE_FIJO_N_S,
        'verde_fijo_o_s': VERDE_FIJO_O_S,
        'horizonte_mpc': HORIZONTE_MPC,
        'con_ambulancias': CON_AMBULANCIAS,
        'frenado_limitado': FRENADO_LIMITADO,
        'semillas': SEMILLAS,
        'minutos_por_corrida': MINUTOS_POR_CORRIDA,
        'minutos_de_calentamiento': MINUTOS_DE_CALENTAMIENTO,
        'niveles': [],
    }

    hechas = 0

    for nivel in NIVELES_DE_TRAFICO:
        parametros = armar_parametros(nivel)
        demanda_total = nivel['demanda_n'] + nivel['demanda_o']
        grado = demanda_total / FLUJO_SATURACION_POR_HORA

        print("-" * 78)
        print(f" TRAFICO {nivel['nombre'].upper()}: "
              f"{nivel['demanda_n']:.0f} + {nivel['demanda_o']:.0f} = {demanda_total:.0f} veh/h "
              f"(y = {grado:.2f})")
        print("-" * 78)
        print(f"{'Controlador':<26}{'Demora':>9}{'Desv':>7}{'Maxima':>9}"
              f"{'Norte':>8}{'Oeste':>8}{'Flujo':>8}{'Afuera':>8}")

        registro_nivel = {
            'nombre': nivel['nombre'],
            'demanda_n': nivel['demanda_n'],
            'demanda_o': nivel['demanda_o'],
            'grado_de_saturacion': grado,
            'controladores': {},
        }

        for controlador in CONTROLADORES:
            corridas = []
            for semilla in SEMILLAS:
                resultado = ejecutar_simulacion_headless(controlador, semilla, parametros,
                                                         frames, frames_calentamiento)
                corridas.append(resultado)
                hechas = hechas + 1

            fila = {
                'demora_control_media': promediar(corridas, 'demora_control_media'),
                'desviacion': desviacion(corridas, 'demora_control_media'),
                'demora_control_maxima': promediar(corridas, 'demora_control_maxima'),
                'demora_control_media_n': promediar(corridas, 'demora_control_media_n'),
                'demora_control_media_o': promediar(corridas, 'demora_control_media_o'),
                'demora_en_rojo_media': promediar(corridas, 'demora_media'),
                'autos_cruzados': promediar(corridas, 'autos_cruzados'),
                'flujo_cruzado_por_hora': promediar(corridas, 'flujo_cruzado_por_hora'),
                'sin_entrar': promediar(corridas, 'sin_entrar'),
                'por_semilla': [],
            }
            for indice, semilla in enumerate(SEMILLAS):
                fila['por_semilla'].append({
                    'semilla': semilla,
                    'demora_control_media': corridas[indice]['demora_control_media'],
                    'demora_control_maxima': corridas[indice]['demora_control_maxima'],
                    'autos_cruzados': corridas[indice]['autos_cruzados'],
                    'flujo_cruzado_por_hora': corridas[indice]['flujo_cruzado_por_hora'],
                    'sin_entrar': corridas[indice]['sin_entrar'],
                })

            registro_nivel['controladores'][controlador] = fila

            print(f"{controlador:<26}"
                  f"{fila['demora_control_media']:>9.2f}"
                  f"{fila['desviacion']:>7.2f}"
                  f"{fila['demora_control_maxima']:>9.2f}"
                  f"{fila['demora_control_media_n']:>8.2f}"
                  f"{fila['demora_control_media_o']:>8.2f}"
                  f"{fila['flujo_cruzado_por_hora']:>8.0f}"
                  f"{fila['sin_entrar']:>8.1f}")

        salida['niveles'].append(registro_nivel)
        print()

    if os.path.isdir(CARPETA_RESULTADOS) == False:
        os.makedirs(CARPETA_RESULTADOS)

    ruta = os.path.join(CARPETA_RESULTADOS, f"comparacion_{NOMBRE_DEL_ENSAYO}.json")
    with open(ruta, "w", encoding="utf-8") as archivo:
        json.dump(salida, archivo, indent=2, ensure_ascii=False)

    print("=" * 78)
    print("  Demora = demora de control promedio, en segundos por vehiculo.")
    print("  Maxima = peor demora de un vehiculo, promediada entre semillas.")
    print("  Norte y Oeste = la misma demora, separada por acceso.")
    print("  Flujo = vehiculos por hora efectivamente despachados.")
    print("  Afuera = vehiculos que al terminar seguian esperando para entrar.")
    print()
    print(f"  Resultados guardados en: {ruta}")
    print("=" * 78)


if __name__ == "__main__":
    main()
