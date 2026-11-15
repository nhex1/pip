# =====================================================================
# CONFIGURACIÓN GENERAL Y PARÁMETROS FÍSICOS
# =====================================================================

# Dimensiones de la ventana
ANCHO = 800
ALTO = 800
FPS = 60  # Fotogramas por segundo (velocidad de la simulación)

# Paleta de colores RGB
COLOR_FONDO = (30, 160, 50)        # Verde pasto
COLOR_CALLE = (60, 60, 60)         # Gris asfalto
COLOR_LINEA_FRENO = (180, 0, 255)  # Violeta vibrante
COLOR_LOTE = (0, 0, 0)             # Negro: marca a los autos del lote (solo controlador heurístico)

# La ambulancia se dibuja como un auto blanco con una cruz verde encima
COLOR_AMBULANCIA = (255, 255, 255)
COLOR_CRUZ_AMBULANCIA = (0, 170, 0)

# =====================================================================
# ESCALA DEL MODELO
# =====================================================================
# Todas las magnitudes físicas se declaran en unidades reales (metros,
# segundos, km/h) y recién después se convierten a píxeles y cuadros.
# De esa manera el simulador se puede contrastar contra valores de
# campo en lugar de trabajar con números arbitrarios de pantalla.

# La ventana cubre un tramo de calle de este largo, lo que fija la
# escala espacial del modelo.
LARGO_CALLE_M = 100.0
ESCALA = LARGO_CALLE_M / ALTO        # metros por píxel

# Un cuadro de simulación dura lo mismo que un cuadro de pantalla: el
# modelo corre en tiempo real.
CUADROS_POR_SEGUNDO = FPS
DT = 1.0 / CUADROS_POR_SEGUNDO       # segundos por cuadro

# ---------------------------------------------------------------------
# GEOMETRÍA, EN UNIDADES REALES
# ---------------------------------------------------------------------
LARGO_AUTO_M = 5.0
ANCHO_AUTO_M = 2.5
DISTANCIA_SEGURA_M = 1.9     # separación entre parachoques con la cola detenida
ANCHO_CALLE_M = 10.0         # dos autos entran en el área de cruce

CENTRO_X = ANCHO // 2
CENTRO_Y = ALTO // 2
ANCHO_CALLE = int(round(ANCHO_CALLE_M / ESCALA))
TAMANIO_AUTO = (int(round(ANCHO_AUTO_M / ESCALA)), int(round(LARGO_AUTO_M / ESCALA)))
DISTANCIA_SEGURA = DISTANCIA_SEGURA_M / ESCALA

# ---------------------------------------------------------------------
# CINEMÁTICA, EN UNIDADES REALES
# ---------------------------------------------------------------------
VELOCIDAD_LIBRE_KMH = 40.0
# La aceleración de arranque está calibrada para que la descarga de una
# cola reproduzca el intervalo de saturación medido en campo (dos
# segundos entre vehículos consecutivos). Sin ella los vehículos
# saldrían de la cola ya a velocidad de régimen y el acceso
# descargaría unas tres veces más rápido de lo que descarga en la calle.
ACELERACION_MS2 = 2.3

# Tiempo que tarda un conductor detenido en reaccionar y empezar a
# moverse cuando se libera el camino.
#
# Queda en cero. El mecanismo está implementado en vehiculo.py por si
# se quiere activar. Con un segundo de reacción el flujo de saturación
# medido casi no cambia (1696 veh/h contra 1701), porque la distancia
# de seguimiento absorbe la demora; lo que cambia es el tiempo libre
# hasta el cruce, que pasa de 4,97 a 5,97 segundos.
REACCION_S = 0.0

# Tiempo de seguimiento: cuantos segundos de recorrido deja un conductor
# entre su frente y el parachoques del de adelante.
#
# Sin esto la separacion seria siempre DISTANCIA_SEGURA_M, es decir 1,9 m
# tanto detenido como a 40 km/h, y el acceso descargaria a 5800 veh/h, tres
# veces lo que descarga una calle real. En la calle la distancia de
# seguimiento crece con la velocidad, y es lo que fija el intervalo de
# saturacion.
#
# La separacion de equilibrio queda en DISTANCIA_SEGURA_M + velocidad por
# este tiempo: detenido son los 1,9 m de siempre, y a 40 km/h son unos 20 m.
TIEMPO_DE_SEGUIMIENTO_S = 1.5

# Desaceleración de frenado. Solo se usa si en el lanzador se activa el
# frenado limitado; por defecto el frenado es instantáneo.
DESACELERACION_MS2 = 3.0

# Por debajo de esta velocidad un vehículo se considera detenido.
VELOCIDAD_DETENIDO_MS = 0.1

VELOCIDAD_MAXIMA_AUTO = (VELOCIDAD_LIBRE_KMH / 3.6) / ESCALA * DT   # px por cuadro
ACELERACION = ACELERACION_MS2 / ESCALA * DT * DT                    # px por cuadro al cuadrado
CUADROS_REACCION = int(round(REACCION_S * CUADROS_POR_SEGUNDO))
CUADROS_DE_SEGUIMIENTO = TIEMPO_DE_SEGUIMIENTO_S * CUADROS_POR_SEGUNDO
VELOCIDAD_DETENIDO = VELOCIDAD_DETENIDO_MS / ESCALA * DT              # px por cuadro


# ---------------------------------------------------------------------
# FLUJO DE SATURACIÓN
# ---------------------------------------------------------------------
# No es un valor supuesto: se midió sobre el propio simulador, con
# verde permanente y cola siempre presente, y es el que los
# controladores usan como capacidad del acceso. Queda dentro del rango
# que se observa en calles urbanas con carriles angostos y fricción
# lateral, por debajo de los 1900 veh/h de un carril en condiciones
# ideales.
#
# Si se cambia la geometría, la velocidad o la aceleración, hay que
# volver a medirlo y actualizar este número, porque de él dependen el
# plan de Webster y el modelo de predicción de los MPC.
FLUJO_SATURACION_POR_HORA = 1701.0
FLUJO_SATURACION = FLUJO_SATURACION_POR_HORA / 3600.0    # veh/s
INTERVALO_SATURACION = 1.0 / FLUJO_SATURACION            # s entre vehículos

# ---------------------------------------------------------------------
# CAPACIDAD DE ALMACENAMIENTO DEL ACCESO
# ---------------------------------------------------------------------
# Cuántos vehículos detenidos entran entre el punto de ingreso y la
# línea de detención. Es el techo físico de la cola de un acceso: por
# más demanda que haya, el controlador nunca va a leer una cola más
# larga que esta, porque los vehículos que sobran quedan esperando
# aguas arriba.
#
# De este número salen los umbrales con los que el MPC2 cambia de
# ponderación, para que los tres intervalos repartan el rango que la
# calle realmente puede mostrar y no un rango inventado.
LARGO_DEL_ACCESO_M = (CENTRO_Y - ANCHO_CALLE / 2) * ESCALA
ESPACIO_POR_VEHICULO_M = LARGO_AUTO_M + DISTANCIA_SEGURA_M
VEHICULOS_EN_EL_ACCESO = int(LARGO_DEL_ACCESO_M / ESPACIO_POR_VEHICULO_M)
VEHICULOS_EN_LA_INTERSECCION = 2 * VEHICULOS_EN_EL_ACCESO

# El MPC2 decide con la suma de las dos colas, así que los umbrales se
# expresan sobre el total y parten el rango en tres partes iguales.
UMBRAL_X_MPC2 = VEHICULOS_EN_LA_INTERSECCION // 3
UMBRAL_Y_MPC2 = 2 * VEHICULOS_EN_LA_INTERSECCION // 3

# ---------------------------------------------------------------------
# DEMANDA
# ---------------------------------------------------------------------
# Se declara en vehículos por hora, que es la unidad de un aforo, y se
# convierte a la probabilidad de que entre un vehículo en cada cuadro.
def tasa_por_cuadro(vehiculos_por_hora):
    return vehiculos_por_hora / 3600.0 * DT


def vehiculos_por_hora(tasa_por_cuadro_dada):
    return tasa_por_cuadro_dada / DT * 3600.0


# ---------------------------------------------------------------------
# LÍMITES DEL PLAN QUE CALCULA WEBSTER, EN SEGUNDOS
# ---------------------------------------------------------------------
CICLO_MINIMO = 20
CICLO_MAXIMO = 120
VERDE_MINIMO = 3
SATURACION_MAXIMA = 0.90

# Cada cuántos segundos vuelve a decidir el MPC
SEGUNDOS_DECISION_MPC = 1.0

INTERVALO_DECISION_MPC = int(round(SEGUNDOS_DECISION_MPC * CUADROS_POR_SEGUNDO))
