import pygame
import numpy as np
import random

from configuracion import *
from vehiculo import Auto
from controlador_adaptativo import resolver_mpc_adaptativo
from interfaz import abrir_menu_configuracion, dibujar_entorno, dibujar_panel_telemetria, dibujar_pantalla_pausa

# =====================================================================
# SIMULACIÓN HEADLESS (Sin gráficos, rápida)
# =====================================================================
def ejecutar_simulacion_headless(seed, lambda_n, lambda_o, mpc_params, horizonte, frames_totales):
    random.seed(seed)
    np.random.seed(seed)
    
    autos = []
    estado_semaforo = 'N_VERDE'
    estado_objetivo = 'N_VERDE'
    
    temporizador_mpc = 0
    INTERVALO_MPC = 60
    TIEMPO_AMARILLO = 90
    
    autos_pasaron = 0
    demora_total = 0.0
    
    for frame in range(frames_totales):
        if estado_semaforo == 'N_VERDE' or estado_semaforo == 'O_VERDE':
            temporizador_mpc += 1
            if temporizador_mpc >= INTERVALO_MPC:
                ultimo_fue_oeste = (estado_semaforo == 'O_VERDE')
                
                cantidad_n = sum(1 for c in autos if c.direccion == 'N' and not c.cruzo)
                cantidad_o = sum(1 for c in autos if c.direccion == 'O' and not c.cruzo)
                
                proximo_estado_optimo, _, _, _, _ = resolver_mpc_adaptativo(
                    cantidad_n, cantidad_o, lambda_n, lambda_o, ultimo_fue_oeste, mpc_params, horizonte=horizonte
                )
                
                if proximo_estado_optimo != estado_semaforo:
                    estado_objetivo = proximo_estado_optimo
                    estado_semaforo = 'CAMBIANDO_AMARILLO'
                
                temporizador_mpc = 0

        elif estado_semaforo == 'CAMBIANDO_AMARILLO':
            temporizador_mpc += 1
            if temporizador_mpc > TIEMPO_AMARILLO:
                estado_semaforo = estado_objetivo 
                temporizador_mpc = 0
                
        # Generación de autos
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
        
        # Mover autos
        autos_activos = []
        for auto in autos:
            if auto.direccion == 'N':
                auto.mover(autos_norte, estado_semaforo)
            elif auto.direccion == 'O':
                auto.mover(autos_oeste, estado_semaforo)
            
            if auto.cruzo and not hasattr(auto, 'contado'):
                autos_pasaron += 1
                auto.contado = True
            
            if auto.direccion == 'N' and auto.y > ALTO + 100:
                demora_total += auto.tiempo_espera
            elif auto.direccion == 'O' and auto.x > ANCHO + 100:
                demora_total += auto.tiempo_espera
            else:
                autos_activos.append(auto)
                
        autos = autos_activos
    
    for auto in autos:
        demora_total += auto.tiempo_espera
    
    return {
        "autos_pasaron": autos_pasaron,
        "demora_total": demora_total
    }


def principal():
    config = abrir_menu_configuracion()
    
    lambda_n = config['Lambda_N']
    lambda_o = config['Lambda_O']
    seed = config['Seed']
    horizonte = config['Horizonte']
    mpc_params = config['mpc_params']

    if config.get('Modo_Headless', False):
        frames_headless = int(config['Minutos'] * 60 * FPS)
        
        print(f"\n[INFO] Ejecutando simulación Headless por {config['Minutos']} minuto(s)...")
        print(f"       Seed: {seed} | λ_N: {lambda_n:.3f} | λ_O: {lambda_o:.3f}")
        print(f"       Umbrales: X={mpc_params['umbral_x']}, Y={mpc_params['umbral_y']}")
        
        resultado = ejecutar_simulacion_headless(
            seed, lambda_n, lambda_o, mpc_params, horizonte, frames_headless
        )
        
        print("\n" + "=" * 55)
        print(" RESULTADOS HEADLESS (MPC 2 - Adaptativo) ".center(55, "="))
        print("=" * 55)
        print(f"  Autos que pasaron:   {resultado['autos_pasaron']}")
        print(f"  Demora acumulada:    {resultado['demora_total']:.2f} segundos")
        print("=" * 55 + "\n")

    print("[INFO] Abriendo visualización interactiva de Pygame...")

    pygame.init()
    pantalla = pygame.display.set_mode((ANCHO, ALTO))
    pygame.display.set_caption("Gemelo Digital - MPC con Ponderación Adaptativa Continua")
    reloj = pygame.time.Clock()
    
    random.seed(seed)
    np.random.seed(seed)
    
    autos = []
    total_cruzaron = 0
    demora_acumulada = 0.0
    penalidad_total = 0
    tiempo_simulacion = 0.0
    
    estado_semaforo = 'N_VERDE' 
    estado_objetivo = 'N_VERDE' 
    
    temporizador_mpc = 0
    INTERVALO_MPC = 60 
    TIEMPO_AMARILLO = 90  
    
    costo_j_actual = 0.0 
    peso_qn = 1.0
    peso_qo = 1.0
    peso_r = 0.1

    ejecutando = True
    pausado = False

    while ejecutando:
        pantalla.fill(COLOR_FONDO)
        
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                ejecutando = False
            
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

        autos_norte = [c for c in autos if c.direccion == 'N']
        autos_oeste = [c for c in autos if c.direccion == 'O']

        cantidad_n = sum(1 for auto in autos_norte if auto.cruzo == False)
        cantidad_o = sum(1 for auto in autos_oeste if auto.cruzo == False)

        # ==============================================================
        # BUCLE DE CONTROL MPC ADAPTATIVO
        # ==============================================================
        if pausado == False:
            tiempo_simulacion += 1 / FPS

            if estado_semaforo == 'N_VERDE' or estado_semaforo == 'O_VERDE':
                temporizador_mpc += 1
                
                if temporizador_mpc >= INTERVALO_MPC:
                    
                    ultimo_fue_oeste = (estado_semaforo == 'O_VERDE')
                    
                    proximo_estado_optimo, costo_j_actual, peso_qn, peso_qo, peso_r = resolver_mpc_adaptativo(
                        cantidad_n, cantidad_o, lambda_n, lambda_o, ultimo_fue_oeste, mpc_params, horizonte=horizonte
                    )
                    
                    if proximo_estado_optimo != estado_semaforo:
                        estado_objetivo = proximo_estado_optimo
                        estado_semaforo = 'CAMBIANDO_AMARILLO'
                    
                    temporizador_mpc = 0

            elif estado_semaforo == 'CAMBIANDO_AMARILLO':
                temporizador_mpc += 1
                if temporizador_mpc > TIEMPO_AMARILLO:
                    estado_semaforo = estado_objetivo 
                    temporizador_mpc = 0

            # ==============================================================
            # FÍSICAS Y LIMPIEZA
            # ==============================================================
            if np.random.poisson(lambda_n) > 0:
                espacio_libre = True
                for auto in autos:
                    if auto.direccion == 'N' and auto.y < DISTANCIA_SEGURA: 
                        espacio_libre = False
                if espacio_libre == True:
                    autos.append(Auto('N'))

            if np.random.poisson(lambda_o) > 0:
                espacio_libre = True
                for auto in autos:
                    if auto.direccion == 'O' and auto.x < DISTANCIA_SEGURA: 
                        espacio_libre = False
                if espacio_libre == True:
                    autos.append(Auto('O'))

            penalidad_total = 0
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

        dibujar_entorno(pantalla, estado_semaforo)
        for auto in autos:
            auto.dibujar(pantalla)

        penalidad_mostrar = sum(c.tiempo_espera for c in autos) if pausado else penalidad_total
        demora_acumulada_realtime = demora_acumulada + penalidad_mostrar

        dibujar_panel_telemetria(pantalla, estado_semaforo, total_cruzaron, penalidad_mostrar, demora_acumulada_realtime,
                                 tiempo_simulacion, horizonte, peso_qn, peso_qo, peso_r, costo_j_actual, cantidad_n, cantidad_o, lambda_n, lambda_o)
                                 
        if pausado == True:
            dibujar_pantalla_pausa(pantalla)

        pygame.display.flip()
        reloj.tick(FPS)

    pygame.quit()

if __name__ == "__main__":
    principal()