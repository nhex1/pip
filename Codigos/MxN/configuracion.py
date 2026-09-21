# =====================================================================
# CONFIGURACIÓN GENERAL Y TOPOLOGÍA DINÁMICA MxN
# =====================================================================

ANCHO = 1400
ALTO = 900
FPS = 60

COLOR_FONDO = (34, 139, 34)
COLOR_CALLE = (60, 60, 60)
COLOR_LINEA_FRENO = (255, 255, 255)

ANCHO_CARRIL_BASE = 40
TAMANIO_AUTO_V_BASE = (20, 35)
TAMANIO_AUTO_H_BASE = (35, 20)
DISTANCIA_SEGURA_BASE = 15
VELOCIDAD_MIN_BASE = 1.2
VELOCIDAD_MAX_BASE = 1.8

ANCHO_CARRIL = 40
TAMANIO_AUTO_V = (20, 35)
TAMANIO_AUTO_H = (35, 20)
DISTANCIA_SEGURA = 15
VELOCIDAD_MIN = 1.2
VELOCIDAD_MAX = 1.8

CALLES_V = []
CALLES_H = []

MAX_AUTOS_V = 5
MAX_AUTOS_H = 5

HUD_WIDTH = 300
HUD_RIGHT_WIDTH = 300

M_GLOBAL = 0
N_GLOBAL = 0

def configurar_red(M, N, mult_vel=1.0):
    global ANCHO, ALTO, CALLES_V, CALLES_H, M_GLOBAL, N_GLOBAL, MAX_AUTOS_V, MAX_AUTOS_H
    M_GLOBAL = M
    N_GLOBAL = N
    
    CALLES_V.clear()
    CALLES_H.clear()
    
    MAX_W = 1400 - HUD_WIDTH - HUD_RIGHT_WIDTH
    MAX_H = 900
    
    # Calcular el espaciado S (idéntico para V y H para hacer una grilla cuadrada)
    S = min(250, MAX_W / (M + 1), MAX_H / (N + 1))
    
    # Ajustar la resolución de la pantalla para envolver perfectamente la grilla
    ANCHO = int(HUD_WIDTH + HUD_RIGHT_WIDTH + S * (M + 1))
    ALTO = int(S * (N + 1))
    
    # Altura mínima para que entre el HUD izquierdo o derecho
    # El HUD izquierdo necesita aprox: 320 + (M + N) * 26
    # El HUD derecho necesita aprox: 200 + N * 18 * 4
    min_hud_h = max(340 + M * 26 + N * 26, 200 + N * 18 * 4)
    if ALTO < min_hud_h:
        ALTO = min_hud_h
        
    # ESCALADO PROPORCIONAL
    global ANCHO_CARRIL, TAMANIO_AUTO_V, TAMANIO_AUTO_H, DISTANCIA_SEGURA, VELOCIDAD_MIN, VELOCIDAD_MAX
    F = S / 250.0
    ANCHO_CARRIL = max(10, int(ANCHO_CARRIL_BASE * F))
    TAMANIO_AUTO_V = (max(5, int(TAMANIO_AUTO_V_BASE[0] * F)), max(8, int(TAMANIO_AUTO_V_BASE[1] * F)))
    TAMANIO_AUTO_H = (max(8, int(TAMANIO_AUTO_H_BASE[0] * F)), max(5, int(TAMANIO_AUTO_H_BASE[1] * F)))
    DISTANCIA_SEGURA = max(4, int(DISTANCIA_SEGURA_BASE * F))
    
    VELOCIDAD_MIN = VELOCIDAD_MIN_BASE * F * mult_vel
    VELOCIDAD_MAX = VELOCIDAD_MAX_BASE * F * mult_vel
    
    for i in range(M):
        CALLES_V.append(int(HUD_WIDTH + S + i * S - ANCHO_CARRIL // 2))
        
    for j in range(N):
        CALLES_H.append(int(S + j * S - ANCHO_CARRIL // 2))

    espacio_libre = S - ANCHO_CARRIL
    
    largo_auto_v = TAMANIO_AUTO_V[1] + DISTANCIA_SEGURA
    largo_auto_h = TAMANIO_AUTO_H[0] + DISTANCIA_SEGURA
    
    MAX_AUTOS_V = max(1, int(espacio_libre / largo_auto_v))
    MAX_AUTOS_H = max(1, int(espacio_libre / largo_auto_h))
