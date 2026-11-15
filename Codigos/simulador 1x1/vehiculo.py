import math
import pygame
import random
from configuracion import *

# ---------------------------------------------------------------------
# MODELO DE FRENADO
# ---------------------------------------------------------------------
# Por defecto el frenado es instantáneo: el vehículo mantiene su
# velocidad hasta el último cuadro y se detiene de golpe detrás del
# obstáculo. Es el modelo simplificado con el que se hizo el ensayo de
# los controladores.
#
# Con el frenado limitado activado, el vehículo empieza a frenar antes y
# no supera la desaceleración indicada. Se activa desde el lanzador.
FRENADO_LIMITADO = False
DESACELERACION = DESACELERACION_MS2 / ESCALA * DT * DT   # px por cuadro al cuadrado


def configurar_frenado(limitado, desaceleracion_ms2=DESACELERACION_MS2):
    global FRENADO_LIMITADO, DESACELERACION
    FRENADO_LIMITADO = limitado
    DESACELERACION = desaceleracion_ms2 / ESCALA * DT * DT

def _medir_tiempo_libre():
    """
    Mide cuánto tarda un vehículo en llegar a la intersección sin
    encontrar ni luz roja ni otro vehículo adelante. Es la referencia
    contra la que se calcula la demora de control.

    El vehículo de referencia entra a velocidad de régimen, igual que
    los del simulador. Si entrara desde el reposo, la referencia
    incluiría un tramo de aceleración que los vehículos reales no pagan
    al entrar, y a todos les aparecería una demora que nadie esperó.
    """
    posicion = -float(TAMANIO_AUTO[1])
    velocidad = VELOCIDAD_MAXIMA_AUTO
    cuadros = CUADROS_REACCION
    while posicion <= CENTRO_Y and cuadros < 100000:
        velocidad = min(VELOCIDAD_MAXIMA_AUTO, velocidad + ACELERACION)
        posicion = posicion + velocidad
        cuadros = cuadros + 1
    return cuadros * DT


TIEMPO_LIBRE_HASTA_CRUCE = _medir_tiempo_libre()


class Auto:
    def __init__(self, direccion, es_ambulancia=False):
        self.direccion = direccion            # 'N' (Norte) u 'O' (Oeste)
        self.es_ambulancia = es_ambulancia
        # Entra a velocidad de régimen: un vehículo que aparece a cien
        # metros de la intersección viene rodando, no arrancando. Si
        # entrara desde el reposo tardaría 2,45 s en despejar el punto
        # de ingreso en lugar de 0,62 s, y bloquearía la entrada a los
        # que vienen atrás por un motivo que no es del tránsito.
        self.velocidad = VELOCIDAD_MAXIMA_AUTO
        self.velocidad_maxima = VELOCIDAD_MAXIMA_AUTO
        self.tiempo_espera = 0                # Segundos detenido frente a la luz roja
        self.cruzo = False                    # Bandera para saber si ya pasó el cruce
        self.cuadros_en_viaje = 0             # Cuadros transcurridos desde que entró
        self.cuadros_reaccionando = 0         # Cuadros desde que se liberó el camino
        self.demora_control = None            # Se calcula al cruzar (ver abajo)
        # Tiempo que el vehículo esperó aguas arriba para poder entrar
        # a la calle, cuando no había lugar. Lo carga el generador de
        # arribos y se le suma a la demora cuando cruza.
        self.espera_aguas_arriba = 0.0
        # Solo con frenado limitado: el vehículo que ya no llega a
        # detenerse cuando la luz deja de estar en verde sigue de largo.
        self.venia_en_verde = False
        self.pasa_sin_frenar = False

        if self.es_ambulancia == True:
            self.color = COLOR_AMBULANCIA
        else:
            self.color = (random.randint(100, 255), random.randint(100, 255), random.randint(100, 255))

        # -------------------------------------------------------------
        # POSICIONAMIENTO INICIAL
        # -------------------------------------------------------------
        if self.direccion == 'N':
            self.ancho = TAMANIO_AUTO[0]
            self.alto = TAMANIO_AUTO[1]
            self.x = float(CENTRO_X - self.ancho // 2)
            self.y = float(-self.alto)

        elif self.direccion == 'O':
            self.ancho = TAMANIO_AUTO[1]
            self.alto = TAMANIO_AUTO[0]
            self.x = float(-self.ancho)
            self.y = float(CENTRO_Y - self.alto // 2)

    def _aplicar_reaccion(self, velocidad_objetivo):
        """
        Mantiene quieto al vehículo durante el tiempo de reacción.

        Un conductor detenido no arranca en el mismo instante en que se
        libera el camino: tarda en percibirlo y en responder. Eso es lo
        que hace que una cola no salga toda junta sino en una onda, y
        es parte del tiempo que se pierde en cada cambio de fase.
        """
        if self.velocidad > VELOCIDAD_DETENIDO:
            self.cuadros_reaccionando = 0
            return velocidad_objetivo

        if velocidad_objetivo <= 0:
            self.cuadros_reaccionando = 0
            return velocidad_objetivo

        if self.cuadros_reaccionando < CUADROS_REACCION:
            self.cuadros_reaccionando = self.cuadros_reaccionando + 1
            return 0.0

        return velocidad_objetivo

    def _limitar_aceleracion(self, velocidad_objetivo):
        """
        Limita cuánto puede aumentar la velocidad en un cuadro.

        Un vehículo detenido en la cola no sale a velocidad de régimen:
        acelera desde cero, y ese arranque es lo que separa a un
        vehículo del siguiente durante la descarga. El frenado no se
        limita, de modo que la distancia de seguridad se respeta
        siempre.
        """
        if velocidad_objetivo > self.velocidad + ACELERACION:
            return self.velocidad + ACELERACION
        return velocidad_objetivo

    def _velocidad_permitida(self, hueco, obstaculo_detenido):
        """
        Velocidad máxima con la que el vehículo puede avanzar este
        cuadro según el hueco que tiene hasta un obstáculo.

        Si el obstáculo se mueve (el vehículo de adelante durante la
        descarga de la cola), se respeta el tiempo de seguimiento, que
        es lo que fija el flujo de saturación.

        Si el obstáculo está detenido (la línea con luz roja o un
        vehículo parado), el frenado es instantáneo: avanza a su
        velocidad y se detiene en el último cuadro. Con el frenado
        limitado, en cambio, baja la velocidad de a poco para llegar
        detenido sin superar la desaceleración configurada.
        """
        libre = hueco - DISTANCIA_SEGURA
        if libre <= 0:
            return 0.0

        if obstaculo_detenido == False:
            return libre / CUADROS_DE_SEGUIMIENTO

        if FRENADO_LIMITADO == True:
            # Mayor velocidad desde la que todavía se puede frenar en el
            # espacio libre perdiendo DESACELERACION por cuadro.
            velocidad = math.sqrt(DESACELERACION * DESACELERACION + 2.0 * DESACELERACION * libre) - DESACELERACION
            if velocidad < VELOCIDAD_DETENIDO / 10.0:
                return 0.0
            return velocidad

        return libre

    def _decidir_si_pasa(self, esta_en_rojo, distancia_al_freno):
        """
        Solo con frenado limitado. En el cuadro en que la luz deja de
        estar en verde, el vehículo que ya no puede detenerse antes de
        la línea con la desaceleración configurada sigue de largo.
        """
        if esta_en_rojo == False:
            self.venia_en_verde = True
            self.pasa_sin_frenar = False
            return

        if self.venia_en_verde == True and FRENADO_LIMITADO == True:
            distancia_de_frenado = self.velocidad * self.velocidad / (2.0 * DESACELERACION)
            if distancia_de_frenado > distancia_al_freno - DISTANCIA_SEGURA:
                self.pasa_sin_frenar = True
        self.venia_en_verde = False

    def mover(self, autos_adelante, estado_semaforo):
        self.cuadros_en_viaje = self.cuadros_en_viaje + 1
        velocidad_objetivo = self.velocidad_maxima

        # 1. Identificar la línea de detención
        if self.direccion == 'N':
            linea_freno = CENTRO_Y - ANCHO_CALLE // 2 - self.alto
        elif self.direccion == 'O':
            linea_freno = CENTRO_X - ANCHO_CALLE // 2 - self.ancho

        # 2. Leer si le toca luz roja
        esta_en_rojo = False

        if self.direccion == 'N':
            if estado_semaforo != 'N_VERDE':
                esta_en_rojo = True
        elif self.direccion == 'O':
            if estado_semaforo != 'O_VERDE':
                esta_en_rojo = True

        # 3. Radar de obstáculos y frenado físico
        # Se mira la línea de detención (si la luz no está en verde) y el
        # vehículo más cercano de adelante. Cada uno fija una velocidad
        # máxima y el vehículo se queda con la menor.
        if self.direccion == 'N':
            posicion = self.y
            largo = self.alto
        elif self.direccion == 'O':
            posicion = self.x
            largo = self.ancho

        distancia_al_freno = linea_freno - posicion
        self._decidir_si_pasa(esta_en_rojo, distancia_al_freno)

        if esta_en_rojo == True and distancia_al_freno >= 0 and self.pasa_sin_frenar == False:
            velocidad_por_linea = self._velocidad_permitida(distancia_al_freno, True)
            if velocidad_por_linea < velocidad_objetivo:
                velocidad_objetivo = velocidad_por_linea

        distancia_mas_cercana = float('inf')
        auto_mas_cercano = None
        for otro_auto in autos_adelante:
            if self.direccion == 'N':
                posicion_del_otro = otro_auto.y
            else:
                posicion_del_otro = otro_auto.x
            if posicion < posicion_del_otro:
                distancia = posicion_del_otro - (posicion + largo)
                if distancia < distancia_mas_cercana:
                    distancia_mas_cercana = distancia
                    auto_mas_cercano = otro_auto

        if auto_mas_cercano is not None:
            esta_detenido = auto_mas_cercano.velocidad <= VELOCIDAD_DETENIDO
            velocidad_por_auto = self._velocidad_permitida(distancia_mas_cercana, esta_detenido)
            if velocidad_por_auto < velocidad_objetivo:
                velocidad_objetivo = velocidad_por_auto

        velocidad_objetivo = self._aplicar_reaccion(velocidad_objetivo)
        velocidad_objetivo = self._limitar_aceleracion(velocidad_objetivo)

        if self.direccion == 'N':
            self.y = self.y + velocidad_objetivo
        elif self.direccion == 'O':
            self.x = self.x + velocidad_objetivo

        # 4. Actualizar estado del vehículo
        self.velocidad = velocidad_objetivo

        if self.velocidad <= VELOCIDAD_DETENIDO and esta_en_rojo == True:
            self.tiempo_espera = self.tiempo_espera + DT

        ya_cruzo = self.cruzo
        if self.direccion == 'N' and self.y > CENTRO_Y:
            self.cruzo = True
        elif self.direccion == 'O' and self.x > CENTRO_X:
            self.cruzo = True

        # -------------------------------------------------------------
        # DEMORA DE CONTROL
        # -------------------------------------------------------------
        # Es la medida que usa la ingeniería de tránsito para comparar
        # planes de semáforo: el tiempo que el vehículo tardó en llegar
        # a la intersección menos el que habría tardado sin encontrar
        # nada que lo detuviera. A diferencia del tiempo detenido en
        # rojo, incluye el frenado, la espera en la cola con la luz en
        # verde y, sobre todo, el arranque, que es el costo que paga
        # cada vehículo cada vez que el semáforo lo hace parar.
        if ya_cruzo == False and self.cruzo == True:
            tiempo_real = self.cuadros_en_viaje * DT
            self.demora_control = max(0.0, tiempo_real - TIEMPO_LIBRE_HASTA_CRUCE)

    def dibujar(self, superficie):
        pygame.draw.rect(superficie, self.color, (int(self.x), int(self.y), self.ancho, self.alto))

        if self.es_ambulancia == True:
            centro_x = int(self.x) + self.ancho // 2
            centro_y = int(self.y) + self.alto // 2
            largo_brazo = min(self.ancho, self.alto) // 2 - 2
            if largo_brazo < 2:
                largo_brazo = 2
            grosor = 3
            pygame.draw.line(superficie, COLOR_CRUZ_AMBULANCIA, (centro_x - largo_brazo, centro_y), (centro_x + largo_brazo, centro_y), grosor)
            pygame.draw.line(superficie, COLOR_CRUZ_AMBULANCIA, (centro_x, centro_y - largo_brazo), (centro_x, centro_y + largo_brazo), grosor)
