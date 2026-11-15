import pygame
from configuracion import *

pygame.font.init()
fuente = pygame.font.SysFont("arial", 17, bold=True)
fuente_gigante = pygame.font.SysFont("arial", 40, bold=True)

# =====================================================================
# RENDERIZADO VISUAL
# =====================================================================

def dibujar_entorno(pantalla, estado_semaforo):
    pygame.draw.rect(pantalla, COLOR_CALLE, (CENTRO_X - ANCHO_CALLE // 2, 0, ANCHO_CALLE, ALTO))
    pygame.draw.rect(pantalla, COLOR_CALLE, (0, CENTRO_Y - ANCHO_CALLE // 2, ANCHO, ANCHO_CALLE))
    pygame.draw.rect(pantalla, COLOR_CALLE, (CENTRO_X - ANCHO_CALLE // 2, CENTRO_Y - ANCHO_CALLE // 2, ANCHO_CALLE, ANCHO_CALLE))

    pygame.draw.line(pantalla, COLOR_LINEA_FRENO, (CENTRO_X - ANCHO_CALLE // 2, CENTRO_Y - ANCHO_CALLE // 2), (CENTRO_X + ANCHO_CALLE // 2, CENTRO_Y - ANCHO_CALLE // 2), 4)
    pygame.draw.line(pantalla, COLOR_LINEA_FRENO, (CENTRO_X - ANCHO_CALLE // 2, CENTRO_Y - ANCHO_CALLE // 2), (CENTRO_X - ANCHO_CALLE // 2, CENTRO_Y + ANCHO_CALLE // 2), 4)

    if estado_semaforo == 'N_VERDE':
        color_norte = (0, 255, 0)
        color_oeste = (255, 0, 0)
    elif estado_semaforo == 'O_VERDE':
        color_norte = (255, 0, 0)
        color_oeste = (0, 255, 0)
    elif estado_semaforo == 'CAMBIANDO_AMARILLO':
        color_norte = (255, 255, 0)
        color_oeste = (255, 255, 0)
    else:  # TODO_ROJO (solo puede darse con el controlador heurístico)
        color_norte = (255, 0, 0)
        color_oeste = (255, 0, 0)

    # Los círculos se ubican dentro del cuadro negro de la intersección
    # (nunca afuera de él) para que ningún panel del HUD los pueda tapar.
    pygame.draw.circle(pantalla, color_norte, (CENTRO_X + ANCHO_CALLE // 2 - 12, CENTRO_Y - ANCHO_CALLE // 2 + 12), 10)
    pygame.draw.circle(pantalla, color_oeste, (CENTRO_X - ANCHO_CALLE // 2 + 12, CENTRO_Y + ANCHO_CALLE // 2 - 12), 10)


def color_segun_linea(linea_texto):
    if "AMBULANCIA CON PRIORIDAD" in linea_texto or "EMERGENCIA" in linea_texto:
        return (0, 255, 255)
    elif "Score" in linea_texto:
        return (255, 255, 0)
    elif "Autos Cruzados" in linea_texto:
        return (100, 255, 100)
    else:
        return (255, 255, 255)


def dibujar_panel(pantalla, x, y, ancho, lineas):
    alto = len(lineas) * 24 + 20

    fondo_panel = pygame.Surface((ancho, alto))
    fondo_panel.set_alpha(215)
    fondo_panel.fill((0, 0, 0))
    pantalla.blit(fondo_panel, (x, y))

    for indice, linea_texto in enumerate(lineas):
        color_texto = color_segun_linea(linea_texto)
        texto_renderizado = fuente.render(linea_texto, True, color_texto)
        pantalla.blit(texto_renderizado, (x + 10, y + 10 + indice * 24))


def dibujar_panel_telemetria(pantalla, controlador, estado_semaforo, total_cruzaron, penalidad_total, demora_acumulada,
    tiempo_simulacion, autos_norte, autos_oeste, lambda_n, lambda_o, lambda_amb_n, lambda_amb_o,
    modo_ambulancia, direccion_ambulancia, lineas_extra):

    margen = 10
    borde_libre_x_min = CENTRO_X - ANCHO_CALLE // 2
    borde_libre_x_max = CENTRO_X + ANCHO_CALLE // 2
    borde_libre_y_max = CENTRO_Y + ANCHO_CALLE // 2

    ancho_cuadrante_izquierdo = borde_libre_x_min - 2 * margen
    ancho_cuadrante_derecho = ANCHO - borde_libre_x_max - 2 * margen

    x_izquierda = margen
    x_derecha = borde_libre_x_max + margen
    y_arriba = margen
    y_abajo = borde_libre_y_max + margen

    # -------------------------------------------------------------
    # CUADRANTE 1 (arriba-izquierda): identificación de la corrida
    # -------------------------------------------------------------
    lineas_cuadrante_1 = [
        f"--- {controlador.upper()} ---",
        f"Tiempo Simulación: {tiempo_simulacion:.1f} s",
        f"Fase Actual: {estado_semaforo}",
        f"Autos Cruzados: {total_cruzaron} veh",
    ]
    dibujar_panel(pantalla, x_izquierda, y_arriba, ancho_cuadrante_izquierdo, lineas_cuadrante_1)

    # -------------------------------------------------------------
    # CUADRANTE 2 (arriba-derecha): métricas de desempeño
    # -------------------------------------------------------------
    lineas_cuadrante_2 = [
        f"Penalty Score: {penalidad_total:.1f} s",
        f"Demora Acum.: {demora_acumulada:.1f} s",
        "--- ESTADOS (Variables x) ---",
        f"x_1 (Norte): {autos_norte} veh",
        f"x_2 (Oeste): {autos_oeste} veh",
    ]
    dibujar_panel(pantalla, x_derecha, y_arriba, ancho_cuadrante_derecho, lineas_cuadrante_2)

    # -------------------------------------------------------------
    # CUADRANTE 3 (abajo-izquierda): parámetros y datos propios del controlador
    # -------------------------------------------------------------
    lineas_cuadrante_3 = [
        "--- PARÁMETROS POISSON ---",
        f"Autos Norte / Oeste: {lambda_n:.3f} / {lambda_o:.3f}",
        f"Ambulancia Norte / Oeste: {lambda_amb_n:.4f} / {lambda_amb_o:.4f}",
    ]
    for linea in lineas_extra:
        lineas_cuadrante_3.append(linea)
    dibujar_panel(pantalla, x_izquierda, y_abajo, ancho_cuadrante_izquierdo, lineas_cuadrante_3)

    # -------------------------------------------------------------
    # CUADRANTE 4 (abajo-derecha): emergencias y controles
    # -------------------------------------------------------------
    lineas_cuadrante_4 = []
    if modo_ambulancia == True:
        lineas_cuadrante_4.append("--- EMERGENCIA ---")
        lineas_cuadrante_4.append(f"AMBULANCIA CON PRIORIDAD: {direccion_ambulancia}")
    lineas_cuadrante_4.append("--- CONTROLES ---")
    lineas_cuadrante_4.append("Lambda Norte: ARRIBA / ABAJO")
    lineas_cuadrante_4.append("Lambda Oeste: DERECHA / IZQUIERDA")
    lineas_cuadrante_4.append("Pausar/Reanudar: ESPACIO")
    dibujar_panel(pantalla, x_derecha, y_abajo, ancho_cuadrante_derecho, lineas_cuadrante_4)


def dibujar_pantalla_pausa(pantalla):
    superficie_pausa = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
    superficie_pausa.fill((0, 0, 0, 128))

    texto_pausa = fuente_gigante.render("SIMULACIÓN PAUSADA", True, (255, 255, 255))
    rect_texto = texto_pausa.get_rect()
    rect_texto.center = (ANCHO / 2, ALTO / 2)
    pantalla.blit(texto_pausa, rect_texto)
