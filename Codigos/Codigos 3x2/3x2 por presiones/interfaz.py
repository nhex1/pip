import pygame
from configuracion import *

pygame.font.init()
fuente = pygame.font.SysFont("arial", 12, bold=True)
fuente_btn = pygame.font.SysFont("arial", 14, bold=True)
fuente_matriz = pygame.font.SysFont("courier", 22, bold=True)

class Boton:
    def __init__(self, x, y, ancho, alto, texto, color):
        self.rectangulo = pygame.Rect(x, y, ancho, alto)
        self.texto = texto
        self.color = color

    def dibujar(self, superficie):
        pygame.draw.rect(superficie, self.color, self.rectangulo)
        pygame.draw.rect(superficie, (255, 255, 255), self.rectangulo, 1)
        
        texto_render = fuente_btn.render(self.texto, True, (0, 0, 0))
        texto_rect = texto_render.get_rect()
        texto_rect.center = self.rectangulo.center
        superficie.blit(texto_render, texto_rect)

    def fue_clickeado(self, posicion):
        if self.rectangulo.collidepoint(posicion): return True
        return False

def dibujar_red_vial(pantalla, estados_semaforos):
    for v_x in CALLES_V:
        pygame.draw.rect(pantalla, COLOR_CALLE, (v_x, 0, ANCHO_CARRIL, ALTO))
    for h_y in CALLES_H:
        pygame.draw.rect(pantalla, COLOR_CALLE, (0, h_y, 1050, ANCHO_CARRIL))

    for indice_fila, h_y in enumerate(CALLES_H):
        for indice_columna, v_x in enumerate(CALLES_V):
            pygame.draw.line(pantalla, COLOR_LINEA_FRENO, (v_x, h_y - 2), (v_x + ANCHO_CARRIL, h_y - 2), 2)
            pygame.draw.line(pantalla, COLOR_LINEA_FRENO, (v_x, h_y + ANCHO_CARRIL + 2), (v_x + ANCHO_CARRIL, h_y + ANCHO_CARRIL + 2), 2)
            pygame.draw.line(pantalla, COLOR_LINEA_FRENO, (v_x - 2, h_y), (v_x - 2, h_y + ANCHO_CARRIL), 2)
            pygame.draw.line(pantalla, COLOR_LINEA_FRENO, (v_x + ANCHO_CARRIL + 2, h_y), (v_x + ANCHO_CARRIL + 2, h_y + ANCHO_CARRIL), 2) 
            
            estado_luz = estados_semaforos[indice_fila][indice_columna]['estado']
            
            if estado_luz == 'V_VERDE': color_v = (0, 255, 0)
            elif estado_luz == 'V_AMARILLO': color_v = (255, 255, 0)
            else: color_v = (255, 0, 0)
                
            if estado_luz == 'H_VERDE': color_h = (0, 255, 0)
            elif estado_luz == 'H_AMARILLO': color_h = (255, 255, 0)
            else: color_h = (255, 0, 0)

            pygame.draw.circle(pantalla, color_v, (v_x + ANCHO_CARRIL + 10, h_y - 10), 6) 
            pygame.draw.circle(pantalla, color_h, (v_x - 10, h_y + ANCHO_CARRIL + 10), 6) 

def dibujar_panel_derecho(pantalla, X_v, X_h, pausado, estados_semaforos):
    rect_panel = pygame.Rect(1050, 0, 250, ALTO)
    pygame.draw.rect(pantalla, (20, 20, 20), rect_panel)
    pygame.draw.line(pantalla, (100, 100, 100), (1050, 0), (1050, ALTO), 3)

    # 1. MATRICES DE ESTADO FÍSICO
    titulo_x = fuente_btn.render("VECTORES DE ESTADO X(k)", True, (0, 255, 255))
    pantalla.blit(titulo_x, (1070, 10))

    lbl_xv = fuente_btn.render("Matriz Vertical X_v:", True, (255, 255, 0))
    pantalla.blit(lbl_xv, (1070, 35))
    fila0_v = fuente_matriz.render(f"[ {X_v[0,0]:02d}  {X_v[0,1]:02d}  {X_v[0,2]:02d} ]", True, (200, 255, 200))
    fila1_v = fuente_matriz.render(f"[ {X_v[1,0]:02d}  {X_v[1,1]:02d}  {X_v[1,2]:02d} ]", True, (200, 255, 200))
    pantalla.blit(fila0_v, (1070, 60))
    pantalla.blit(fila1_v, (1070, 85))

    lbl_xh = fuente_btn.render("Matriz Horizontal X_h:", True, (255, 255, 0))
    pantalla.blit(lbl_xh, (1070, 120))
    fila0_h = fuente_matriz.render(f"[ {X_h[0,0]:02d}  {X_h[0,1]:02d}  {X_h[0,2]:02d} ]", True, (200, 255, 200))
    fila1_h = fuente_matriz.render(f"[ {X_h[1,0]:02d}  {X_h[1,1]:02d}  {X_h[1,2]:02d} ]", True, (200, 255, 200))
    pantalla.blit(fila0_h, (1070, 145))
    pantalla.blit(fila1_h, (1070, 170))

    # 2. MATRICES DE EMBOTELLAMIENTO REARMADAS (Auditoría Local)
    # Extraemos lo que calculó internamente cada semáforo
    E_v_0 = estados_semaforos[1][0].get('E_v', 0)
    E_v_1 = estados_semaforos[1][1].get('E_v', 0)
    E_v_2 = estados_semaforos[1][2].get('E_v', 0)

    E_h_00 = estados_semaforos[0][1].get('E_h', 0)
    E_h_01 = estados_semaforos[0][2].get('E_h', 0)
    E_h_10 = estados_semaforos[1][1].get('E_h', 0)
    E_h_11 = estados_semaforos[1][2].get('E_h', 0)

    titulo_e = fuente_btn.render("EMBOTELLAMIENTO E(k)", True, (255, 100, 100))
    pantalla.blit(titulo_e, (1070, 210))

    render_ev = fuente_matriz.render(f"Ev: [ {E_v_0:02d}  {E_v_1:02d}  {E_v_2:02d} ]", True, (255, 150, 150))
    pantalla.blit(render_ev, (1070, 235))

    render_eh_0 = fuente_matriz.render(f"Eh: [ {E_h_00:02d}  {E_h_01:02d} ]", True, (255, 150, 150))
    render_eh_1 = fuente_matriz.render(f"    [ {E_h_10:02d}  {E_h_11:02d} ]", True, (255, 150, 150))
    pantalla.blit(render_eh_0, (1070, 260))
    pantalla.blit(render_eh_1, (1070, 285))

    # 3. ESTADO DE PAUSA
    if pausado == True:
        cartel_pausa = fuente_btn.render("[ PAUSADO ]", True, (255, 50, 50))
        pantalla.blit(cartel_pausa, (1070, 320))
        pista_pausa = fuente.render("ESPACIO: Reanudar", True, (200, 200, 200))
        pantalla.blit(pista_pausa, (1070, 335))
    else:
        pista_pausa = fuente.render("ESPACIO: Pausar", True, (150, 150, 150))
        pantalla.blit(pista_pausa, (1070, 325))

    # 4. ESTADO DE NODOS
    titulo_luces = fuente_btn.render("ESTADO DE NODOS u(k)", True, (0, 255, 255))
    pantalla.blit(titulo_luces, (1070, 360))

    def formatear_letra(estado):
        if estado == 'V_VERDE': return 'V '
        if estado == 'H_VERDE': return ' H'
        if estado == 'V_AMARILLO' or estado == 'H_AMARILLO': return 'A ' 
        return '--'

    letra_00 = formatear_letra(estados_semaforos[0][0]['estado'])
    letra_01 = formatear_letra(estados_semaforos[0][1]['estado'])
    letra_02 = formatear_letra(estados_semaforos[0][2]['estado'])
    
    letra_10 = formatear_letra(estados_semaforos[1][0]['estado'])
    letra_11 = formatear_letra(estados_semaforos[1][1]['estado'])
    letra_12 = formatear_letra(estados_semaforos[1][2]['estado'])

    texto_f0 = f"[ {letra_00}  {letra_01}  {letra_02} ]"
    texto_f1 = f"[ {letra_10}  {letra_11}  {letra_12} ]"

    pantalla.blit(fuente_matriz.render(texto_f0, True, (255, 255, 255)), (1070, 385))
    pantalla.blit(fuente_matriz.render(texto_f1, True, (255, 255, 255)), (1070, 410))


def dibujar_panel_izquierdo(pantalla, pos_x, pos_y, btn_v_subir, btn_v_bajar, btn_h_subir, btn_h_bajar, lambdas_v, lambdas_h, cantidad_autos):
    fondo_hud = pygame.Surface((210, 260))
    fondo_hud.set_alpha(230)
    fondo_hud.fill((15, 15, 15))
    pantalla.blit(fondo_hud, (pos_x, pos_y))

    titulo_v = fuente.render(f"--- INYECCIÓN VERTICAL (↓) ---", True, (255, 255, 0))
    pantalla.blit(titulo_v, (pos_x + 5, pos_y + 15))

    for i in range(3):
        texto = fuente.render(f"Calle V{i+1}: {lambdas_v[i]:.3f}", True, (200, 255, 200))
        pantalla.blit(texto, (pos_x + 5, pos_y + 42 + i * 26))
        btn_v_subir[i].dibujar(pantalla)
        btn_v_bajar[i].dibujar(pantalla)

    titulo_h = fuente.render(f"--- INYECCIÓN HORIZONTAL (→) ---", True, (255, 255, 0))
    pantalla.blit(titulo_h, (pos_x + 5, pos_y + 120))

    for i in range(2):
        texto = fuente.render(f"Calle H{i+1}: {lambdas_h[i]:.3f}", True, (200, 255, 200))
        pantalla.blit(texto, (pos_x + 5, pos_y + 147 + i * 26))
        btn_h_subir[i].dibujar(pantalla)
        btn_h_bajar[i].dibujar(pantalla)
        
    texto_activos = fuente.render(f"Vehículos Activos: {cantidad_autos}", True, (255, 255, 255))
    pantalla.blit(texto_activos, (pos_x + 5, pos_y + 225))