import pygame
import numpy as np
import random

# 1. Importaciones de nuestros módulos
from configuracion import *
from vehiculo import Auto
from controlador_semaforo import actualizar_fase_semaforo
from interfaz import abrir_menu_configuracion, dibujar_entorno, dibujar_panel_telemetria, dibujar_pantalla_pausa

# =====================================================================
# SIMULACIÓN HEADLESS (Sin gráficos, rápida)
# =====================================================================
def ejecutar_simulacion_headless(seed, tiempo_verde_n, tiempo_verde_o, tiempo_amarillo, lambda_n, lambda_o, frames_totales):
    random.seed(seed)
    np.random.seed(seed)
    
    autos = []
    estado_semaforo = 'N_VERDE'
    temporizador_semaforo = 0
    
    autos_pasaron = 0
    demora_total = 0.0
    
    for frame in range(frames_totales):
        # 1. Semáforo
        estado_semaforo, temporizador_semaforo = actualizar_fase_semaforo(
            estado_semaforo, temporizador_semaforo, tiempo_verde_n, tiempo_verde_o, tiempo_amarillo
        )
        
        # 2. Generación de autos
        autos_norte = [c for c in autos if c.direccion == 'N']
        autos_oeste = [c for c in autos if c.direccion == 'O']
        
        if np.random.poisson(lambda_n) > 0:
            if not any(c.y < DISTANCIA_SEGURA for c in autos_norte):
                nuevo = Auto('N')
                autos.append(nuevo)
                autos_norte.append(nuevo)
        
        if np.random.poisson(lambda_o) > 0:
            if not any(c.x < DISTANCIA_SEGURA for c in autos_oeste):
                nuevo = Auto('O')
                autos.append(nuevo)
                autos_oeste.append(nuevo)
        
        # 3. Mover autos
        autos_activos = []
        for auto in autos:
            if auto.direccion == 'N':
                auto.mover(autos_norte, estado_semaforo)
            elif auto.direccion == 'O':
                auto.mover(autos_oeste, estado_semaforo)
            
            if auto.cruzo and not hasattr(auto, 'contado'):
                autos_pasaron += 1
                auto.contado = True
            
            # Limpieza
            if auto.direccion == 'N' and auto.y > ALTO + 100:
                demora_total += auto.tiempo_espera
            elif auto.direccion == 'O' and auto.x > ANCHO + 100:
                demora_total += auto.tiempo_espera
            else:
                autos_activos.append(auto)
                
        autos = autos_activos
    
    # Sumar demoras de los que quedaron atrapados al cortarse el tiempo
    for auto in autos:
        demora_total += auto.tiempo_espera
    
    return {
        "autos_pasaron": autos_pasaron,
        "demora_total": demora_total
    }


# =====================================================================
# PROGRAMA PRINCIPAL
# =====================================================================
def principal():
    # 1. Mostrar menú y obtener configuración
    config = abrir_menu_configuracion()
    
    seed = config['Seed']
    tiempo_verde_n = config['Verde_N'] * FPS
    tiempo_verde_o = config['Verde_O'] * FPS
    tiempo_amarillo = config['Amarillo'] * FPS
    lambda_n = config['Lambda_N']
    lambda_o = config['Lambda_O']
    
    # 2. Simulación Headless (Opcional)
    if config.get('Modo_Headless', False):
        frames_headless = int(config['Minutos'] * 60 * FPS)
        
        print(f"\n[INFO] Ejecutando simulación Headless por {config['Minutos']} minuto(s)...")
        print(f"       Seed: {seed} | Verde N: {config['Verde_N']}s | Verde O: {config['Verde_O']}s | Amarillo: {config['Amarillo']}s")
        print(f"       λ_N: {lambda_n:.3f} | λ_O: {lambda_o:.3f}")
        
        resultado = ejecutar_simulacion_headless(
            seed, tiempo_verde_n, tiempo_verde_o, tiempo_amarillo,
            lambda_n, lambda_o, frames_headless
        )
        
        print("\n" + "=" * 55)
        print(" RESULTADOS HEADLESS (Timers Fijos 1x1) ".center(55, "="))
        print("=" * 55)
        print(f"  Autos que pasaron:   {resultado['autos_pasaron']}")
        print(f"  Demora acumulada:    {resultado['demora_total']:.2f} segundos")
        print("=" * 55 + "\n")
    
    print("[INFO] Abriendo visualización interactiva de Pygame...")
    
    # 3. Reiniciar semilla para que la visualización sea idéntica
    random.seed(seed)
    np.random.seed(seed)
    
    # 4. Iniciar Pygame Visual
    pygame.init()
    pantalla = pygame.display.set_mode((ANCHO, ALTO))
    pygame.display.set_caption("Gemelo Digital - Intersección PIP (Timers Fijos)")
    reloj = pygame.time.Clock()
    
    # -----------------------------------------------------------------
    # VARIABLES DE ESTADO DEL SISTEMA
    # -----------------------------------------------------------------
    autos = []
    total_cruzaron = 0
    demora_acumulada = 0.0
    penalidad_total = 0.0
    tiempo_simulacion = 0.0
    
    estado_semaforo = 'N_VERDE' 
    temporizador_semaforo = 0

    ejecutando = True
    pausado = False

    # =================================================================
    # BUCLE PRINCIPAL
    # =================================================================
    while ejecutando:
        
        # Limpiamos la pantalla con verde pasto
        pantalla.fill(COLOR_FONDO)
        
        # -------------------------------------------------------------
        # 1. LEER EVENTOS DEL TECLADO
        # -------------------------------------------------------------
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                ejecutando = False
            
            # Ajuste manual de tasas de inyección y pausa
            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_UP:
                    lambda_n += 0.005
                elif evento.key == pygame.K_DOWN:
                    lambda_n = max(0.0, lambda_n - 0.005) 
                elif evento.key == pygame.K_RIGHT:
                    lambda_o += 0.005 
                elif evento.key == pygame.K_LEFT:
                    lambda_o = max(0.0, lambda_o - 0.005) 
                elif evento.key == pygame.K_SPACE:
                    pausado = not pausado

        # -------------------------------------------------------------
        # 2. CONTROL DEL SEMÁFORO Y FÍSICAS (Si no está pausado)
        # -------------------------------------------------------------
        if not pausado:
            tiempo_simulacion += 1 / FPS

            # Control del Semáforo
            estado_semaforo, temporizador_semaforo = actualizar_fase_semaforo(
                estado_semaforo, temporizador_semaforo, tiempo_verde_n, tiempo_verde_o, tiempo_amarillo
            )

            # Generación Estocástica de Autos (Poisson)
            direcciones = ['N', 'O']
            for direccion_actual in direcciones:
                tasa_actual = lambda_n if direccion_actual == 'N' else lambda_o
                
                if np.random.poisson(tasa_actual) > 0:
                    espacio_libre = True
                    for auto in autos:
                        if auto.direccion == direccion_actual:
                            if direccion_actual == 'N' and auto.y < DISTANCIA_SEGURA: 
                                espacio_libre = False
                            elif direccion_actual == 'O' and auto.x < DISTANCIA_SEGURA: 
                                espacio_libre = False
                                
                    if espacio_libre:
                        autos.append(Auto(direccion_actual))

            # Físicas de Movimiento y Purga de Memoria
            autos_norte = [c for c in autos if c.direccion == 'N']
            autos_oeste = [c for c in autos if c.direccion == 'O']

            penalidad_total = 0.0
            autos_activos = []

            for auto in autos:
                if auto.direccion == 'N': 
                    auto.mover(autos_norte, estado_semaforo)
                elif auto.direccion == 'O': 
                    auto.mover(autos_oeste, estado_semaforo)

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

        # -------------------------------------------------------------
        # 3. DIBUJAR TODO EN PANTALLA
        # -------------------------------------------------------------
        dibujar_entorno(pantalla, estado_semaforo)
        
        for auto in autos:
            auto.dibujar(pantalla)

        autos_n_vivos = sum(1 for c in autos if c.direccion == 'N' and not c.cruzo)
        autos_o_vivos = sum(1 for c in autos if c.direccion == 'O' and not c.cruzo)
        penalidad_mostrar = sum(c.tiempo_espera for c in autos) if pausado else penalidad_total
        demora_acumulada_realtime = demora_acumulada + penalidad_mostrar

        dibujar_panel_telemetria(pantalla, estado_semaforo, total_cruzaron, penalidad_mostrar, demora_acumulada_realtime, tiempo_simulacion, autos_n_vivos, autos_o_vivos, lambda_n, lambda_o)

        if pausado:
            dibujar_pantalla_pausa(pantalla)

        pygame.display.flip()
        reloj.tick(FPS)

    pygame.quit()

if __name__ == "__main__":
    principal()