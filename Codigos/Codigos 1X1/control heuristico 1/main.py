import pygame
import numpy as np

# 1. Importacion de módulos
from configuracion import *
from vehiculo import Auto
from controlador_lotes import actualizar_maquina_estados
from interfaz import dibujar_entorno, dibujar_panel_telemetria, dibujar_pantalla_pausa

def principal():
    pygame.init()
    pantalla = pygame.display.set_mode((ANCHO, ALTO))
    pygame.display.set_caption("Gemelo Digital - Vaciado Exhaustivo por Lotes")
    reloj = pygame.time.Clock()
    
    # -----------------------------------------------------------------
    # VARIABLES DE ESTADO DEL SISTEMA
    # -----------------------------------------------------------------
    autos = []
    total_cruzaron = 0
    demora_acumulada = 0.0
    
    estado_semaforo = 'TODO_ROJO' 
    estado_objetivo = 'TODO_ROJO' 
    ultimo_verde = 'V' 
    temporizador_semaforo = 0
    
    lambda_v = 0.015 
    lambda_h = 0.015 

    # Posición de los sensores de espira virtuales
    # (Justo antes de la línea de detención)
    linea_freno_v = CENTRO_Y - ANCHO_CALLE // 2 - TAMANIO_AUTO[1]
    linea_freno_h = CENTRO_X - ANCHO_CALLE // 2 - TAMANIO_AUTO[1]

    ejecutando = True
    pausado = False

    # =================================================================
    # BUCLE PRINCIPAL
    # =================================================================
    while ejecutando:
        
        pantalla.fill(COLOR_FONDO)
        
        # -------------------------------------------------------------
        # 1. LEER EVENTOS DEL TECLADO
        # -------------------------------------------------------------
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                ejecutando = False
            
            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_UP:
                    lambda_v += 0.005
                elif evento.key == pygame.K_DOWN:
                    lambda_v = max(0.0, lambda_v - 0.005) 
                elif evento.key == pygame.K_RIGHT:
                    lambda_h += 0.005 
                elif evento.key == pygame.K_LEFT:
                    lambda_h = max(0.0, lambda_h - 0.005) 
                elif evento.key == pygame.K_SPACE:
                    if pausado == True:
                        pausado = False
                    else:
                        pausado = True

        # Filtrar listas por dirección
        autos_verticales = []
        for c in autos:
            if c.direccion == 'V':
                autos_verticales.append(c)
                
        autos_horizontales = []
        for c in autos:
            if c.direccion == 'H':
                autos_horizontales.append(c)

        # -------------------------------------------------------------
        # 2. LECTURA DE SENSORES DE ESPIRA
        # -------------------------------------------------------------
        sensor_v = False
        for auto in autos_verticales:
            if auto.cruzo == False:
                # Si el auto está dentro del rango del sensor (cerca de la línea)
                if auto.y >= linea_freno_v - DISTANCIA_SEGURA - 5:
                    sensor_v = True
                    break
                    
        sensor_h = False
        for auto in autos_horizontales:
            if auto.cruzo == False:
                if auto.x >= linea_freno_h - DISTANCIA_SEGURA - 5:
                    sensor_h = True
                    break

        # Contar cuántos autos hay en cola para el controlador
        cantidad_v = 0
        for auto in autos_verticales:
            if auto.cruzo == False: cantidad_v += 1
            
        cantidad_h = 0
        for auto in autos_horizontales:
            if auto.cruzo == False: cantidad_h += 1

        # -------------------------------------------------------------
        # 3. ACTUALIZAR MATEMÁTICA Y FÍSICA (Si no está pausado)
        # -------------------------------------------------------------
        penalidad_total = 0
        
        if pausado == False:
            
            # Ejecutar Controlador Heurístico
            estado_semaforo, estado_objetivo, ultimo_verde, temporizador_semaforo = actualizar_maquina_estados(
                estado_semaforo, estado_objetivo, ultimo_verde, temporizador_semaforo,
                sensor_v, sensor_h, cantidad_v, cantidad_h, 
                autos_verticales, autos_horizontales
            )

            # Generador Vertical
            if np.random.poisson(lambda_v) > 0:
                espacio_libre = True
                for auto in autos:
                    if auto.direccion == 'V' and auto.y < DISTANCIA_SEGURA: 
                        espacio_libre = False
                if espacio_libre == True:
                    autos.append(Auto('V'))

            # Generador Horizontal
            if np.random.poisson(lambda_h) > 0:
                espacio_libre = True
                for auto in autos:
                    if auto.direccion == 'H' and auto.x < DISTANCIA_SEGURA: 
                        espacio_libre = False
                if espacio_libre == True:
                    autos.append(Auto('H'))

            # Físicas y limpieza
            autos_activos = []
            for auto in autos:
                if auto.direccion == 'V': 
                    auto.mover(autos_verticales, estado_semaforo)
                elif auto.direccion == 'H': 
                    auto.mover(autos_horizontales, estado_semaforo)

                penalidad_total += auto.tiempo_espera

                dentro_limites_x = auto.x >= -100 and auto.x <= ANCHO + 100
                dentro_limites_y = auto.y >= -100 and auto.y <= ALTO + 100

                if dentro_limites_x and dentro_limites_y:
                    autos_activos.append(auto)
                    if auto.cruzo == True and hasattr(auto, 'contado') == False:
                        total_cruzaron += 1
                        auto.contado = True
                else:
                    demora_acumulada += auto.tiempo_espera
                        
            autos = autos_activos
        else:
            # Si está pausado, recalculamos la penalidad visualmente nada más
            for auto in autos:
                penalidad_total += auto.tiempo_espera

        # -------------------------------------------------------------
        # 4. DIBUJAR TODO EN PANTALLA
        # -------------------------------------------------------------
        dibujar_entorno(pantalla, estado_semaforo)
        
        for auto in autos:
            auto.dibujar(pantalla)

        dibujar_panel_telemetria(pantalla, estado_semaforo, total_cruzaron, penalidad_total, 
                                 sensor_v, sensor_h, cantidad_v, cantidad_h, lambda_v, lambda_h, demora_acumulada)

        if pausado == True:
            dibujar_pantalla_pausa(pantalla)

        pygame.display.flip()
        reloj.tick(FPS)

    pygame.quit()

if __name__ == "__main__":
    principal()