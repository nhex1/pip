import pygame
import numpy as np
import random
import sys

from configuracion import configurar_red
import configuracion
from vehiculo import Auto
from controladores import evaluar_costo_local, ejecutar_timer_fijo
from interfaz import abrir_menu_configuracion, Boton, dibujar_red_vial, dibujar_panel_izquierdo, dibujar_matrices

def calcular_matrices_densidad(autos, M, N):
    X_v = np.zeros((N, M), dtype=int)
    X_h = np.zeros((N, M), dtype=int)

    for auto in autos:
        if auto.cruzo: continue

        if auto.direccion == 'V':
            columna = auto.indice_calle
            for fila, pos_y in enumerate(configuracion.CALLES_H):
                if auto.y + auto.alto <= pos_y:
                    X_v[fila, columna] += 1
                    break
        elif auto.direccion == 'H':
            fila = auto.indice_calle
            for columna, pos_x in enumerate(configuracion.CALLES_V):
                if auto.x + auto.ancho <= pos_x:
                    X_h[fila, columna] += 1
                    break
                    
    return X_v, X_h

def ejecutar_simulacion_headless(M, N, seed, algoritmo, tiempo_verde_v, tiempo_verde_h, tiempo_amarillo, lambdas_v, lambdas_h, frames_totales):
    random.seed(seed)
    np.random.seed(seed)
    
    autos = []
    estados_semaforos = []
    for _ in range(N):
        fila = []
        for _ in range(M):
            estado = random.choice(['V_VERDE', 'H_VERDE'])
            fila.append({'estado': estado, 'temporizador': 0, 'E_v': 0, 'E_h': 0})
        estados_semaforos.append(fila)
        
    autos_pasaron = 0
    bloqueos_spawn = 0
    demora_total = 0.0
    spillback_delay_total = 0.0
    autos_sufrieron_embotellamiento = 0
    
    limite_y = configuracion.ALTO + 100
    limite_x = configuracion.ANCHO + 100
    
    for frame in range(frames_totales):
        X_v, X_h = calcular_matrices_densidad(autos, M, N)
        
        for j in range(N):
            for i in range(M):
                if algoritmo == "Anti-Embotellamiento":
                    estados_semaforos[j][i] = evaluar_costo_local(estados_semaforos[j][i], j, i, X_v, X_h, tiempo_amarillo)
                else:
                    estados_semaforos[j][i] = ejecutar_timer_fijo(estados_semaforos[j][i], tiempo_verde_v, tiempo_verde_h, tiempo_amarillo)
                    
        # PRE-AGRUPAR AUTOS PARA OPTIMIZACIÓN O(N)
        autos_v_por_calle = [[] for _ in range(M)]
        autos_h_por_calle = [[] for _ in range(N)]
        for auto in autos:
            if auto.direccion == 'V': autos_v_por_calle[auto.indice_calle].append(auto)
            else: autos_h_por_calle[auto.indice_calle].append(auto)

        for i in range(M):
            if np.random.poisson(lambdas_v[i]) > 0:
                espacio_seguro = True
                for auto in autos_v_por_calle[i]:
                    if auto.y < configuracion.DISTANCIA_SEGURA: 
                        espacio_seguro = False
                if espacio_seguro: 
                    nuevo_auto = Auto('V', i)
                    autos.append(nuevo_auto)
                    autos_v_por_calle[i].append(nuevo_auto)
                else:
                    bloqueos_spawn += 1

        for i in range(N):
            if np.random.poisson(lambdas_h[i]) > 0:
                espacio_seguro = True
                for auto in autos_h_por_calle[i]:
                    if auto.x < configuracion.HUD_WIDTH + configuracion.DISTANCIA_SEGURA: 
                        espacio_seguro = False
                if espacio_seguro: 
                    nuevo_auto = Auto('H', i)
                    autos.append(nuevo_auto)
                    autos_h_por_calle[i].append(nuevo_auto)
                else:
                    bloqueos_spawn += 1
                    
        autos_activos = []
        for auto in autos:
            if auto.direccion == 'V': autos_en_mi_calle = autos_v_por_calle[auto.indice_calle]
            else: autos_en_mi_calle = autos_h_por_calle[auto.indice_calle]
            
            auto.mover(autos_en_mi_calle, X_v, X_h, estados_semaforos)
            
            if auto.cruzo:
                if not hasattr(auto, 'contado'):
                    autos_pasaron += 1
                    demora_total += auto.tiempo_espera
                    spillback_delay_total += auto.tiempo_embotellamiento
                    if auto.sufrio_embotellamiento:
                        autos_sufrieron_embotellamiento += 1
                    auto.contado = True
                    
            if auto.direccion == 'V' and auto.y > limite_y:
                pass
            elif auto.direccion == 'H' and auto.x > limite_x:
                pass
            else:
                autos_activos.append(auto)
                
        autos = autos_activos
        
    return {
        "autos_pasaron": autos_pasaron,
        "bloqueos_spawn": bloqueos_spawn,
        "demora_total": demora_total,
        "spillback_delay": spillback_delay_total,
        "autos_embotellados": autos_sufrieron_embotellamiento
    }

def principal():
    # 1. Mostrar menú y obtener configuración
    config = abrir_menu_configuracion()
    
    M = config['M']
    N = config['N']
    seed = config['Seed']
    algoritmo = config['Algoritmo']
    tiempo_verde_v = config['Verde_V'] * configuracion.FPS
    tiempo_verde_h = config['Verde_H'] * configuracion.FPS
    tiempo_amarillo = config['Amarillo'] * configuracion.FPS
    velocidad_mult = config['Velocidad']
    
    # 2. Configurar motor global (Geometría MxN)
    configuracion.configurar_red(M, N, velocidad_mult)
    random.seed(seed)
    np.random.seed(seed)

    # 3. Simulación Headless Comparativa (Opcional)
    if config.get('Modo_Headless', True):
        lambdas_v = [config['Lambda'] for _ in range(M)]
        lambdas_h = [config['Lambda'] for _ in range(N)]
        frames_headless = int(config['Minutos'] * 60 * configuracion.FPS)
        
        print(f"\n[INFO] Ejecutando simulación Headless por {config['Minutos']} minutos...")
        res_fijo = ejecutar_simulacion_headless(M, N, seed, "Timers Fijos", tiempo_verde_v, tiempo_verde_h, tiempo_amarillo, lambdas_v, lambdas_h, frames_headless)
        res_mpc = ejecutar_simulacion_headless(M, N, seed, "Anti-Embotellamiento", tiempo_verde_v, tiempo_verde_h, tiempo_amarillo, lambdas_v, lambdas_h, frames_headless)
        
        def diff_pct(val_mpc, val_fijo):
            if val_fijo == 0: return "N/A"
            diff = ((val_mpc - val_fijo) / val_fijo) * 100
            return f"{diff:+.1f}%"
            
        print("\n" + "="*80)
        print(" COMPARATIVA HEADLESS ".center(80, "="))
        print("="*80)
        print(f"{'Métrica':<25} | {'Timers Fijos':<15} | {'Anti-Embot.':<15} | {'Diferencia'}")
        print("-" * 80)
        print(f"{'Autos que pasaron':<25} | {res_fijo['autos_pasaron']:<15} | {res_mpc['autos_pasaron']:<15} | {diff_pct(res_mpc['autos_pasaron'], res_fijo['autos_pasaron'])}")
        print(f"{'Tiempo Espera (s)':<25} | {res_fijo['demora_total']:<15.2f} | {res_mpc['demora_total']:<15.2f} | {diff_pct(res_mpc['demora_total'], res_fijo['demora_total'])}")
        print(f"{'Embotellamiento T (s)':<25} | {res_fijo['spillback_delay']:<15.2f} | {res_mpc['spillback_delay']:<15.2f} | {diff_pct(res_mpc['spillback_delay'], res_fijo['spillback_delay'])}")
        print(f"{'Autos Embotellados':<25} | {res_fijo['autos_embotellados']:<15} | {res_mpc['autos_embotellados']:<15} | {diff_pct(res_mpc['autos_embotellados'], res_fijo['autos_embotellados'])}")
        print(f"{'Autos Perdidos (Spawn)':<25} | {res_fijo['bloqueos_spawn']:<15} | {res_mpc['bloqueos_spawn']:<15} | {diff_pct(res_mpc['bloqueos_spawn'], res_fijo['bloqueos_spawn'])}")
        print("="*80 + "\n")
        
    print("[INFO] Abriendo visualización interactiva de Pygame...")

    # 4. Iniciar Pygame Visual
    pygame.init()
    
    pantalla = pygame.display.set_mode((configuracion.ANCHO, configuracion.ALTO))
    pygame.display.set_caption(f"Gemelo Digital - {algoritmo} ({M}x{N})")
    reloj = pygame.time.Clock()
    
    # Reiniciar semilla para que la visualización empiece fresca desde el mismo seed
    random.seed(seed)
    np.random.seed(seed)
    
    autos = []
    
    estados_semaforos = []
    for _ in range(N):
        fila = []
        for _ in range(M):
            estado = random.choice(['V_VERDE', 'H_VERDE'])
            fila.append({'estado': estado, 'temporizador': 0, 'E_v': 0, 'E_h': 0})
        estados_semaforos.append(fila)

    lambdas_v = [config['Lambda'] for _ in range(M)]
    lambdas_h = [config['Lambda'] for _ in range(N)]

    btn_v_subir, btn_v_bajar = [], []
    pos_y = 45 # 20 + 25 (titulo)
    for i in range(M):
        btn_v_subir.append(Boton(200, pos_y, 20, 20, "+", (150, 255, 150)))
        btn_v_bajar.append(Boton(225, pos_y, 20, 20, "-", (255, 150, 150)))
        pos_y += 26
        
    pos_y += 35 # +10 margin + 25 titulo
    btn_h_subir, btn_h_bajar = [], []
    for i in range(N):
        btn_h_subir.append(Boton(200, pos_y, 20, 20, "+", (150, 255, 150)))
        btn_h_bajar.append(Boton(225, pos_y, 20, 20, "-", (255, 150, 150)))
        pos_y += 26
        
    btn_pausa = Boton(20, 0, 260, 40, "PAUSAR / REANUDAR (P)", (150, 150, 255))
    
    frames_totales_pygame = 0
    limite_frames_pygame = int(config['Minutos'] * 60 * configuracion.FPS)

    ejecutando = True
    pausado = False
    
    # Métricas
    autos_pasaron = 0
    bloqueos_spawn = 0
    demora_total = 0.0
    spillback_delay_total = 0.0
    autos_sufrieron_embotellamiento = 0

    while ejecutando:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                ejecutando = False
            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_p:
                    pausado = not pausado
            if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                pos = pygame.mouse.get_pos()
                for i in range(M):
                    if btn_v_subir[i].fue_clickeado(pos): lambdas_v[i] += 0.005
                    if btn_v_bajar[i].fue_clickeado(pos): lambdas_v[i] = max(0.005, lambdas_v[i] - 0.005)
                for i in range(N):
                    if btn_h_subir[i].fue_clickeado(pos): lambdas_h[i] += 0.005
                    if btn_h_bajar[i].fue_clickeado(pos): lambdas_h[i] = max(0.005, lambdas_h[i] - 0.005)
                if btn_pausa.fue_clickeado(pos):
                    pausado = not pausado

        pantalla.fill(configuracion.COLOR_FONDO)

        if pausado == False:
            frames_totales_pygame += 1
            if frames_totales_pygame == limite_frames_pygame:
                pausado = True
                
            X_v, X_h = calcular_matrices_densidad(autos, M, N)
            
            # 1. Controladores
            for j in range(N):
                for i in range(M):
                    if algoritmo == "Anti-Embotellamiento":
                        estados_semaforos[j][i] = evaluar_costo_local(estados_semaforos[j][i], j, i, X_v, X_h, tiempo_amarillo)
                    else:
                        estados_semaforos[j][i] = ejecutar_timer_fijo(estados_semaforos[j][i], tiempo_verde_v, tiempo_verde_h, tiempo_amarillo)

            # PRE-AGRUPAR AUTOS PARA OPTIMIZACIÓN O(N)
            autos_v_por_calle = [[] for _ in range(M)]
            autos_h_por_calle = [[] for _ in range(N)]
            for auto in autos:
                if auto.direccion == 'V': autos_v_por_calle[auto.indice_calle].append(auto)
                else: autos_h_por_calle[auto.indice_calle].append(auto)

            # 2. Inyección de tráfico
            for i in range(M):
                if np.random.poisson(lambdas_v[i]) > 0:
                    espacio_seguro = True
                    for auto in autos_v_por_calle[i]:
                        if auto.y < configuracion.DISTANCIA_SEGURA: 
                            espacio_seguro = False
                    if espacio_seguro: 
                        nuevo_auto = Auto('V', i)
                        autos.append(nuevo_auto)
                        autos_v_por_calle[i].append(nuevo_auto)
                    else:
                        bloqueos_spawn += 1

            for i in range(N):
                if np.random.poisson(lambdas_h[i]) > 0:
                    espacio_seguro = True
                    for auto in autos_h_por_calle[i]:
                        if auto.x < configuracion.HUD_WIDTH + configuracion.DISTANCIA_SEGURA: 
                            espacio_seguro = False
                    if espacio_seguro: 
                        nuevo_auto = Auto('H', i)
                        autos.append(nuevo_auto)
                        autos_h_por_calle[i].append(nuevo_auto)
                    else:
                        bloqueos_spawn += 1

            # 3. Cinemática y Métricas
            autos_activos = []
            for auto in autos:
                if auto.direccion == 'V': autos_en_mi_calle = autos_v_por_calle[auto.indice_calle]
                else: autos_en_mi_calle = autos_h_por_calle[auto.indice_calle]
                
                auto.mover(autos_en_mi_calle, X_v, X_h, estados_semaforos)
                
                if auto.cruzo:
                    if not hasattr(auto, 'contado'):
                        autos_pasaron += 1
                        demora_total += auto.tiempo_espera
                        spillback_delay_total += auto.tiempo_embotellamiento
                        if auto.sufrio_embotellamiento:
                            autos_sufrieron_embotellamiento += 1
                        auto.contado = True
                        
                # Criterio de limpieza
                limite_y = configuracion.ALTO + 100
                limite_x = configuracion.ANCHO + 100
                
                if auto.direccion == 'V' and auto.y > limite_y:
                    pass
                elif auto.direccion == 'H' and auto.x > limite_x:
                    pass
                else:
                    autos_activos.append(auto)
                    
            autos = autos_activos

        # Renderizado
        dibujar_red_vial(pantalla, estados_semaforos)
        for auto in autos:
            auto.dibujar(pantalla)
            
        dibujar_panel_izquierdo(pantalla, lambdas_v, lambdas_h, btn_v_subir, btn_v_bajar, btn_h_subir, btn_h_bajar, len(autos), autos_pasaron, demora_total, spillback_delay_total, algoritmo, btn_pausa, frames_totales_pygame)
        dibujar_matrices(pantalla, X_v, X_h, estados_semaforos, M, N)

        pygame.display.flip()
        reloj.tick(configuracion.FPS)

    pygame.quit()
    
    # Imprimir resumen en consola al terminar
    print("\n" + "="*50)
    print(" RESUMEN DE LA SIMULACIÓN MxN ".center(50, "="))
    print("="*50)
    print(f"Topología:           {M}x{N} ({M} Verticales, {N} Horizontales)")
    print(f"Controlador:         {algoritmo}")
    print(f"Semilla (Seed):      {seed}")
    print("-" * 50)
    print(f"Autos que pasaron:   {autos_pasaron}")
    print(f"Bloqueos de Spawn:   {bloqueos_spawn} autos perdidos")
    print(f"Tiempo Espera Total: {demora_total:.2f} segundos")
    print(f"Embotellamiento T:   {spillback_delay_total:.2f} s ({autos_sufrieron_embotellamiento} autos sufrieron embotellamiento)")
    print("="*50 + "\n")

if __name__ == "__main__":
    principal()
