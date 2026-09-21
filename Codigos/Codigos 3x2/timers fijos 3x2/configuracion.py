# =====================================================================
# CONFIGURACIÓN GENERAL Y TOPOLOGÍA DE LA RED VIAL
# =====================================================================

# Dimensiones de la ventana principal
ANCHO = 1300
ALTO = 800
FPS = 60 # Fotogramas por segundo (Velocidad a la que corre el simulador)

# Paleta de colores RGB
COLOR_FONDO = (34, 139, 34)          # Verde pasto
COLOR_CALLE = (60, 60, 60)           # Gris asfalto
COLOR_LINEA_FRENO = (255, 255, 255)  # Blanco para las sendas peatonales

# Geometría de las calles
ANCHO_CARRIL = 40

# Posiciones exactas de las avenidas en la pantalla
CALLES_V = [250, 550, 850]  # Eje X de las 3 avenidas verticales
CALLES_H = [250, 550]       # Eje Y de las 2 avenidas horizontales

# Tamaños de los vehículos dependiendo de su orientación
TAMANIO_AUTO_V = (20, 35)   # (Ancho, Largo) para los que bajan
TAMANIO_AUTO_H = (35, 20)   # (Ancho, Largo) para los que van a la derecha
DISTANCIA_SEGURA = 15       # Espacio mínimo para no chocar (Frenado microscópico)

# Restricción física macroscópica
MAX_AUTOS_POR_CUADRA = 5    # C_max: Límite de saturación antes del colapso (Spillback)