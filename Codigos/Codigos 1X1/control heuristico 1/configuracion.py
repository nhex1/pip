# =====================================================================
# CONFIGURACIÓN GENERAL Y PARÁMETROS FÍSICOS
# =====================================================================

# Dimensiones de la ventana
ANCHO = 800
ALTO = 800
FPS = 60 # Fotogramas por segundo (Velocidad de la simulación)

# Paleta de colores RGB
COLOR_FONDO = (30, 160, 50)          # Verde pasto
COLOR_CALLE = (60, 60, 60)           # Gris asfalto
COLOR_LINEA_FRENO = (180, 0, 255)    # Violeta vibrante
COLOR_LOTE = (0, 0, 0)               # Negro: Marca a los autos que entraron en el lote de cruce

# Geometría de la intersección
CENTRO_X = ANCHO // 2
CENTRO_Y = ALTO // 2
ANCHO_CALLE = 60  

# Parámetros de los vehículos
TAMANIO_AUTO = (20, 40)              # (Ancho, Largo)
DISTANCIA_SEGURA = 15                # Espacio libre mínimo entre autos