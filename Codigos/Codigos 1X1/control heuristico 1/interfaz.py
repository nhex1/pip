import pygame
from configuracion import *

pygame.font.init()
fuente = pygame.font.SysFont("arial", 18, bold=True)
fuente_gigante = pygame.font.SysFont("arial", 40, bold=True)

# =====================================================================
# RENDERIZADO VISUAL
# =====================================================================

def dibujar_entorno(pantalla, estado_semaforo):
    # 1. Asfalto
    pygame.draw.rect(pantalla, COLOR_CALLE, (CENTRO_X - ANCHO_CALLE//2, 0, ANCHO_CALLE, ALTO)) 
    pygame.draw.rect(pantalla, COLOR_CALLE, (0, CENTRO_Y - ANCHO_CALLE//2, ANCHO, ANCHO_CALLE)) 
    pygame.draw.rect(pantalla, COLOR_CALLE, (CENTRO_X - ANCHO_CALLE//2, CENTRO_Y - ANCHO_CALLE//2, ANCHO_CALLE, ANCHO_CALLE))

    # 2. Líneas violetas
    pygame.draw.line(pantalla, COLOR_LINEA_FRENO, (CENTRO_X - ANCHO_CALLE//2, CENTRO_Y - ANCHO_CALLE//2), (CENTRO_X + ANCHO_CALLE//2, CENTRO_Y - ANCHO_CALLE//2), 4)
    pygame.draw.line(pantalla, COLOR_LINEA_FRENO, (CENTRO_X - ANCHO_CALLE//2, CENTRO_Y - ANCHO_CALLE//2), (CENTRO_X - ANCHO_CALLE//2, CENTRO_Y + ANCHO_CALLE//2), 4)

    # 3. Lógica de colores de los faros
    if estado_semaforo == 'V_VERDE':
        color_v = (0, 255, 0)
        color_h = (255, 0, 0)
    elif estado_semaforo == 'H_VERDE':
        color_v = (255, 0, 0)
        color_h = (0, 255, 0)
    elif estado_semaforo == 'TODO_ROJO':
        color_v = (255, 0, 0)
        color_h = (255, 0, 0)
    else: # CAMBIANDO_AMARILLO
        color_v = (255, 255, 0)
        color_h = (255, 255, 0)

    # 4. Dibujar círculos
    pygame.draw.circle(pantalla, color_v, (CENTRO_X + ANCHO_CALLE, CENTRO_Y - ANCHO_CALLE), 15) 
    pygame.draw.circle(pantalla, color_h, (CENTRO_X - ANCHO_CALLE, CENTRO_Y + ANCHO_CALLE), 15) 


def dibujar_panel_telemetria(pantalla, estado_semaforo, total_cruzaron, penalidad_total, 
                             sensor_v, sensor_h, autos_v, autos_h, lambda_v, lambda_h, demora_acumulada):
    
    fondo_hud = pygame.Surface((310, 375))
    fondo_hud.set_alpha(210)
    fondo_hud.fill((0, 0, 0))
    pantalla.blit(fondo_hud, (10, 10))

    texto_sensor_v = "DETECTANDO" if sensor_v == True else "Libre"
    texto_sensor_h = "DETECTANDO" if sensor_h == True else "Libre"

    textos_a_mostrar = [
        "--- MÉTRICAS (Estadísticas) ---",
        f"Fase Actual: {estado_semaforo}",
        f"Volumen Cruzado: {total_cruzaron} veh",
        f"Penalty Score: {penalidad_total:.1f} s",
        f"Demora Acum.: {demora_acumulada:.1f} s",
        "--- SENSORES (Espiras) ---",
        f"Sensor Vertical: {texto_sensor_v}",
        f"Sensor Horizontal: {texto_sensor_h}",
        "--- ESTADOS (Variables x) ---",
        f"x_1 (Vertical): {autos_v} veh",
        f"x_2 (Horizontal): {autos_h} veh",
        "--- PARÁMETROS POISSON ---",
        f"Vertical (Flechas ↑/↓): {lambda_v:.3f}",
        f"Horizontal (Flechas →/←): {lambda_h:.3f}",
        "--- CONTROLES ---",
        "Pausar/Reanudar: ESPACIO"
    ]

    for indice, linea_texto in enumerate(textos_a_mostrar):
        if "Score" in linea_texto:
            color_texto = (255, 255, 0)
        elif "DETECTANDO" in linea_texto:
            color_texto = (0, 255, 255)
        elif "Flechas" in linea_texto or "ESPACIO" in linea_texto:
            color_texto = (200, 200, 255)
        else:
            color_texto = (255, 255, 255)
            
        texto_renderizado = fuente.render(linea_texto, True, color_texto)
        pantalla.blit(texto_renderizado, (20, 20 + indice * 24))


def dibujar_pantalla_pausa(pantalla):
    superficie_pausa = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
    superficie_pausa.fill((0, 0, 0, 128)) # Oscurece el fondo
    pantalla.blit(superficie_pausa, (0, 0))
    
    texto_pausa = fuente_gigante.render("PAUSADO", True, (255, 255, 255))
    rect_texto = texto_pausa.get_rect()
    rect_texto.center = (ANCHO / 2, ALTO / 2)
    pantalla.blit(texto_pausa, rect_texto)