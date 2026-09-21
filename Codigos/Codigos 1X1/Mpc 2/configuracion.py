# =====================================================================
# CONFIGURACIÓN GENERAL Y PARÁMETROS FÍSICOS
# =====================================================================

# Dimensiones de la ventana
ANCHO = 800
ALTO = 800
FPS = 60 

# Paleta de colores RGB
COLOR_FONDO = (30, 160, 50)          
COLOR_CALLE = (60, 60, 60)           
COLOR_LINEA_FRENO = (180, 0, 255)    

# Geometría de la intersección simple
CENTRO_X = ANCHO // 2
CENTRO_Y = ALTO // 2
ANCHO_CALLE = 60  

# Parámetros de los vehículos
TAMANIO_AUTO = (20, 40)              
DISTANCIA_SEGURA = 15                

# Límite teórico de saturación para calcular los pesos Q y R
TRAFICO_MAXIMO_ESPERADO = 20.0