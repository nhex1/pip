import pygame
import numpy as np
import random

from configuracion import *
from vehiculo import Auto, configurar_frenado
from lanzador import abrir_menu_configuracion
from dibujo import dibujar_entorno, dibujar_panel_telemetria, dibujar_pantalla_pausa
from paso_control import crear_estado_de_control, avanzar_un_cuadro, leer_estado
from simulacion_headless import (ejecutar_simulacion_headless, generar_arribos,
                                 crear_arribos_pendientes)

# =====================================================================
# PROGRAMA PRINCIPAL
# =====================================================================
def principal():
    # 1. Mostrar el menú y obtener la configuración elegida
    config = abrir_menu_configuracion()

    controlador = config['Controlador']
    seed = config['Seed']

    # Frenado instantáneo (por defecto) o con desaceleración limitada.
    # Vale tanto para la corrida headless como para la visualización.
    configurar_frenado(config['Frenado_Limitado'], config['Desaceleracion'])

    # Todos los parámetros que el lazo de control necesita viajan juntos
    # en un solo diccionario, el mismo que usa la corrida headless.
    parametros = {
        'tiempo_amarillo': int(round(config['Amarillo'] * CUADROS_POR_SEGUNDO)),
        'verde_n': int(round(config['Verde_N'] * CUADROS_POR_SEGUNDO)),
        'verde_o': int(round(config['Verde_O'] * CUADROS_POR_SEGUNDO)),
        'horizonte': config['Horizonte'],
        'mpc_pesos': config['mpc_pesos'],
        'mpc_params': config['mpc_params'],
        'intervalo_mpc': INTERVALO_DECISION_MPC,
        # La demanda se declara en vehículos por hora y se convierte
        # acá a la tasa por cuadro que consume el generador.
        'lambda_n': tasa_por_cuadro(config['Demanda_N']),
        'lambda_o': tasa_por_cuadro(config['Demanda_O']),
        'lambda_amb_n': tasa_por_cuadro(config['Demanda_Ambulancia_N']),
        'lambda_amb_o': tasa_por_cuadro(config['Demanda_Ambulancia_O']),
        'con_ambulancias': config['Con_Ambulancias'],
    }

    # -----------------------------------------------------------------
    # CORRIDA HEADLESS OPCIONAL (sin ventana, antes de la visualización)
    # -----------------------------------------------------------------
    if config['Modo_Headless'] == True:
        frames_headless = int(config['Minutos_Headless'] * 60 * CUADROS_POR_SEGUNDO)

        print(f"\n[INFO] Ejecutando simulación Headless por {config['Minutos_Headless']} minuto(s)...")
        print(f"       Controlador: {controlador} | Seed: {seed} | "
              f"Ambulancias: {'si' if parametros['con_ambulancias'] else 'no'}")

        resultado = ejecutar_simulacion_headless(controlador, seed, parametros, frames_headless)

        print("\n" + "=" * 55)
        print(" RESULTADOS HEADLESS ".center(55, "="))
        print("=" * 55)
        print(f"  Autos cruzados:        {resultado['autos_cruzados']}")
        print(f"  Ambulancias cruzadas:  {resultado['ambulancias_cruzadas']}")
        print(f"  Demora acumulada:      {resultado['demora_acumulada']:.2f} s")
        print(f"  Demora en rojo:        {resultado['demora_media']:.2f} s/veh")
        print(f"  Demora de control:     {resultado['demora_control_media']:.2f} s/veh")
        print(f"  Sin poder entrar:      {resultado['sin_entrar']}")
        print("=" * 55 + "\n")

    random.seed(seed)
    np.random.seed(seed)

    # 2. Iniciar Pygame
    pygame.init()
    pantalla = pygame.display.set_mode((ANCHO, ALTO))
    pygame.display.set_caption(f"Gemelo Digital - Intersección 1x1 ({controlador})")
    reloj = pygame.time.Clock()

    # -----------------------------------------------------------------
    # VARIABLES DE ESTADO DEL SISTEMA
    # -----------------------------------------------------------------
    autos = []
    pendientes = crear_arribos_pendientes()
    total_cruzaron = 0
    demora_acumulada = 0.0
    penalidad_total = 0.0
    tiempo_simulacion = 0.0
    lineas_extra = []

    ctx = crear_estado_de_control(controlador)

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
                # Las flechas suben y bajan la demanda de a 50 veh/h
                paso_demanda = tasa_por_cuadro(50.0)
                if evento.key == pygame.K_UP:
                    parametros['lambda_n'] = parametros['lambda_n'] + paso_demanda
                elif evento.key == pygame.K_DOWN:
                    parametros['lambda_n'] = max(0.0, parametros['lambda_n'] - paso_demanda)
                elif evento.key == pygame.K_RIGHT:
                    parametros['lambda_o'] = parametros['lambda_o'] + paso_demanda
                elif evento.key == pygame.K_LEFT:
                    parametros['lambda_o'] = max(0.0, parametros['lambda_o'] - paso_demanda)
                elif evento.key == pygame.K_SPACE:
                    pausado = not pausado

        if pausado == False:
            tiempo_simulacion = tiempo_simulacion + DT

            # ---------------------------------------------------------
            # 2. LEER EL ESTADO Y DECIDIR
            # ---------------------------------------------------------
            lecturas = leer_estado(autos)
            lineas_extra = avanzar_un_cuadro(ctx, controlador, lecturas, parametros)

            # ---------------------------------------------------------
            # 3. GENERACIÓN ESTOCÁSTICA DE AUTOS Y AMBULANCIAS
            # ---------------------------------------------------------
            generar_arribos(autos, pendientes,
                            parametros['lambda_n'], parametros['lambda_o'],
                            parametros['lambda_amb_n'], parametros['lambda_amb_o'])

            # ---------------------------------------------------------
            # 4. FÍSICAS DE MOVIMIENTO Y PURGA DE MEMORIA
            # ---------------------------------------------------------
            autos_n = []
            autos_o = []
            for auto in autos:
                if auto.direccion == 'N':
                    autos_n.append(auto)
                else:
                    autos_o.append(auto)

            penalidad_total = 0.0
            autos_activos = []

            for auto in autos:
                if auto.direccion == 'N':
                    auto.mover(autos_n, ctx['estado'])
                else:
                    auto.mover(autos_o, ctx['estado'])

                penalidad_total = penalidad_total + auto.tiempo_espera

                dentro_limites_x = auto.x >= -100 and auto.x <= ANCHO + 100
                dentro_limites_y = auto.y >= -100 and auto.y <= ALTO + 100

                if dentro_limites_x and dentro_limites_y:
                    autos_activos.append(auto)
                    if auto.cruzo == True and hasattr(auto, 'contado') == False:
                        total_cruzaron = total_cruzaron + 1
                        auto.contado = True
                else:
                    demora_acumulada = demora_acumulada + auto.tiempo_espera

            autos = autos_activos

        # -------------------------------------------------------------
        # 5. DIBUJAR TODO EN PANTALLA
        # -------------------------------------------------------------
        dibujar_entorno(pantalla, ctx['estado'])

        for auto in autos:
            auto.dibujar(pantalla)

        autos_n_vivos = 0
        autos_o_vivos = 0
        penalidad_mostrar = 0.0
        for auto in autos:
            if auto.cruzo == False:
                if auto.direccion == 'N':
                    autos_n_vivos = autos_n_vivos + 1
                else:
                    autos_o_vivos = autos_o_vivos + 1
            if pausado == True:
                penalidad_mostrar = penalidad_mostrar + auto.tiempo_espera
        if pausado == False:
            penalidad_mostrar = penalidad_total

        demora_acumulada_realtime = demora_acumulada + penalidad_mostrar

        dibujar_panel_telemetria(
            pantalla, controlador, ctx['estado'], total_cruzaron, penalidad_mostrar,
            demora_acumulada_realtime, tiempo_simulacion, autos_n_vivos, autos_o_vivos,
            vehiculos_por_hora(parametros['lambda_n']), vehiculos_por_hora(parametros['lambda_o']),
            vehiculos_por_hora(parametros['lambda_amb_n']), vehiculos_por_hora(parametros['lambda_amb_o']),
            ctx['modo_ambulancia'], ctx['direccion_ambulancia'], lineas_extra
        )

        if pausado == True:
            dibujar_pantalla_pausa(pantalla)

        pygame.display.flip()
        reloj.tick(FPS)

    pygame.quit()


if __name__ == "__main__":
    principal()
