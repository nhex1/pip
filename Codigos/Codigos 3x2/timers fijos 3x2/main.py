import pygame
import numpy as np

# Importaciones de los submódulos
from configuracion import *
from vehiculo import Auto
from controladores_locales import (controlador_nodo_0_0, controlador_nodo_0_1, controlador_nodo_0_2,
                                   controlador_nodo_1_0, controlador_nodo_1_1, controlador_nodo_1_2)
from interfaz import Boton, dibujar_red_vial, dibujar_panel_derecho, dibujar_panel_izquierdo

def principal():
    pygame.init()
    pantalla = pygame.display.set_mode((ANCHO, ALTO))
    pygame.display.set_caption("Gemelo Digital - Nodos Independientes y UI Inferior")
    reloj = pygame.time.Clock()
    
    autos = []
    
    # Estado inicial de los 6 semáforos
    estados_semaforos = [
        [{'estado': 'V_VERDE', 'temporizador': 0}, {'estado': 'H_VERDE', 'temporizador': 0}, {'estado': 'V_VERDE', 'temporizador': 0}],
        [{'estado': 'H_VERDE', 'temporizador': 0}, {'estado': 'V_VERDE', 'temporizador': 0}, {'estado': 'H_VERDE', 'temporizador': 0}]
    ]

    lambdas_v = [0.010, 0.010, 0.010] 
    lambdas_h = [0.015, 0.015] 

    # -------------------------------------------------------------
    # GENERACIÓN DE BOTONES
    # -------------------------------------------------------------
    HUD_X = 15
    HUD_Y = 530
    
    btn_v_subir = []
    btn_v_bajar = []
    for i in range(3):
        pos_y = HUD_Y + 40 + i*26
        btn_v_subir.append(Boton(HUD_X + 150, pos_y, 20, 20, "+", (150, 255, 150)))
        btn_v_bajar.append(Boton(HUD_X + 175, pos_y, 20, 20, "-", (255, 150, 150)))
        
    btn_h_subir = []
    btn_h_bajar = []
    for i in range(2):
        pos_y = HUD_Y + 145 + i*26
        btn_h_subir.append(Boton(HUD_X + 150, pos_y, 20, 20, "+", (150, 255, 150)))
        btn_h_bajar.append(Boton(HUD_X + 175, pos_y, 20, 20, "-", (255, 150, 150)))

    ejecutando = True
    pausado = False
    
    # =================================================================
    # BUCLE PRINCIPAL
    # =================================================================
    while ejecutando:
        pantalla.fill(COLOR_FONDO)
        
        # -------------------------------------------------------------
        # 1. CENSO VIRTUAL (Construcción de Matrices X)
        # -------------------------------------------------------------
        X_v = np.zeros((2, 3), dtype=int)
        X_h = np.zeros((2, 3), dtype=int)
        
        for auto in autos:
            if auto.direccion == 'V':
                if auto.y < CALLES_H[0]: 
                    X_v[0, auto.indice_calle] += 1
                elif auto.y < CALLES_H[1]: 
                    X_v[1, auto.indice_calle] += 1
                    
            elif auto.direccion == 'H':
                if auto.x < CALLES_V[0]: 
                    X_h[auto.indice_calle, 0] += 1
                elif auto.x < CALLES_V[1]: 
                    X_h[auto.indice_calle, 1] += 1
                elif auto.x < CALLES_V[2]: 
                    X_h[auto.indice_calle, 2] += 1

        # -------------------------------------------------------------
        # 2. EVENTOS DEL USUARIO
        # -------------------------------------------------------------
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                ejecutando = False
            elif evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_SPACE:
                    if pausado == True:
                        pausado = False
                    else:
                        pausado = True
                        
            elif evento.type == pygame.MOUSEBUTTONDOWN:
                for i in range(3):
                    if btn_v_subir[i].fue_clickeado(evento.pos): 
                        lambdas_v[i] += 0.002
                    elif btn_v_bajar[i].fue_clickeado(evento.pos): 
                        lambdas_v[i] = max(0.0, lambdas_v[i] - 0.002)
                for i in range(2):
                    if btn_h_subir[i].fue_clickeado(evento.pos): 
                        lambdas_h[i] += 0.002
                    elif btn_h_bajar[i].fue_clickeado(evento.pos): 
                        lambdas_h[i] = max(0.0, lambdas_h[i] - 0.002)

        # -------------------------------------------------------------
        # 3. EJECUCIÓN LÓGICA (Si no está en pausa)
        # -------------------------------------------------------------
        if pausado == False:
            
            # A. Actualizar cada semáforo independientemente
            estados_semaforos[0][0] = controlador_nodo_0_0(estados_semaforos[0][0], X_v, X_h)
            estados_semaforos[0][1] = controlador_nodo_0_1(estados_semaforos[0][1], X_v, X_h)
            estados_semaforos[0][2] = controlador_nodo_0_2(estados_semaforos[0][2], X_v, X_h)
            
            estados_semaforos[1][0] = controlador_nodo_1_0(estados_semaforos[1][0], X_v, X_h)
            estados_semaforos[1][1] = controlador_nodo_1_1(estados_semaforos[1][1], X_v, X_h)
            estados_semaforos[1][2] = controlador_nodo_1_2(estados_semaforos[1][2], X_v, X_h)

            # B. Inyección de tráfico Vertical
            for i in range(len(CALLES_V)):
                if np.random.poisson(lambdas_v[i]) > 0:
                    espacio_seguro = True
                    for auto in autos:
                        if auto.direccion == 'V' and auto.indice_calle == i and auto.y < DISTANCIA_SEGURA: 
                            espacio_seguro = False
                    if espacio_seguro == True: 
                        autos.append(Auto('V', i))

            # C. Inyección de tráfico Horizontal
            for i in range(len(CALLES_H)):
                if np.random.poisson(lambdas_h[i]) > 0:
                    espacio_seguro = True
                    for auto in autos:
                        if auto.direccion == 'H' and auto.indice_calle == i and auto.x < DISTANCIA_SEGURA: 
                            espacio_seguro = False
                    if espacio_seguro == True: 
                        autos.append(Auto('H', i))

            # D. Actualizar movimiento de vehículos
            autos_activos = []
            for auto in autos:
                
                # Filtramos para que el auto solo evalúe choques con autos en su propio carril
                autos_en_mi_calle = []
                for otro_auto in autos:
                    mismo_sentido = otro_auto.direccion == auto.direccion
                    mismo_carril = otro_auto.indice_calle == auto.indice_calle
                    no_soy_yo = otro_auto != auto
                    
                    if mismo_sentido and mismo_carril and no_soy_yo:
                        autos_en_mi_calle.append(otro_auto)
                        
                auto.mover(autos_en_mi_calle, X_v, X_h, estados_semaforos)
                
                # Guardamos los que todavía no cruzaron los límites del mapa
                if auto.cruzo == False: 
                    autos_activos.append(auto)
                    
            autos = autos_activos

        # -------------------------------------------------------------
        # 4. RENDERIZADO (Dibujar en pantalla)
        # -------------------------------------------------------------
        dibujar_red_vial(pantalla, estados_semaforos)
        
        for auto in autos: 
            auto.dibujar(pantalla)

        dibujar_panel_derecho(pantalla, X_v, X_h, pausado, estados_semaforos)
        dibujar_panel_izquierdo(pantalla, HUD_X, HUD_Y, btn_v_subir, btn_v_bajar, btn_h_subir, btn_h_bajar, lambdas_v, lambdas_h, len(autos))

        pygame.display.flip()
        reloj.tick(FPS)

    pygame.quit()

if __name__ == "__main__":
    principal()