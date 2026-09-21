import pygame
import tkinter as tk
from tkinter import messagebox
from configuracion import *

# =====================================================================
# MENÚ TKINTER DE CONFIGURACIÓN
# =====================================================================
def abrir_menu_configuracion():
    root = tk.Tk()
    root.title("Lanzador - Timers Fijos 1x1")
    root.geometry("380x480")
    root.eval('tk::PlaceWindow . center')
    
    config = {}

    # --- Tiempos del Semáforo ---
    tk.Label(root, text="Verde Norte (s):").grid(row=0, column=0, padx=10, pady=8, sticky='e')
    var_verde_n = tk.IntVar(value=4)
    tk.Entry(root, textvariable=var_verde_n, width=12).grid(row=0, column=1, pady=8)

    tk.Label(root, text="Verde Oeste (s):").grid(row=1, column=0, padx=10, pady=8, sticky='e')
    var_verde_o = tk.IntVar(value=4)
    tk.Entry(root, textvariable=var_verde_o, width=12).grid(row=1, column=1, pady=8)

    tk.Label(root, text="Amarillo (s):").grid(row=2, column=0, padx=10, pady=8, sticky='e')
    var_amarillo = tk.IntVar(value=2)
    tk.Entry(root, textvariable=var_amarillo, width=12).grid(row=2, column=1, pady=8)

    # --- Lambdas ---
    tk.Label(root, text="Lambda Norte (tráfico):").grid(row=3, column=0, padx=10, pady=8, sticky='e')
    var_lambda_n = tk.DoubleVar(value=0.015)
    tk.Entry(root, textvariable=var_lambda_n, width=12).grid(row=3, column=1, pady=8)

    tk.Label(root, text="Lambda Oeste (tráfico):").grid(row=4, column=0, padx=10, pady=8, sticky='e')
    var_lambda_o = tk.DoubleVar(value=0.015)
    tk.Entry(root, textvariable=var_lambda_o, width=12).grid(row=4, column=1, pady=8)

    # --- Seed ---
    tk.Label(root, text="Semilla (Seed):").grid(row=5, column=0, padx=10, pady=8, sticky='e')
    var_seed = tk.IntVar(value=42)
    tk.Entry(root, textvariable=var_seed, width=12).grid(row=5, column=1, pady=8)

    # --- Headless ---
    var_headless = tk.BooleanVar(value=False)
    tk.Checkbutton(root, text="Correr simulación en segundo plano (Headless)", variable=var_headless).grid(row=6, column=0, columnspan=2, pady=8)

    tk.Label(root, text="Tiempo Headless (min):").grid(row=7, column=0, padx=10, pady=8, sticky='e')
    var_minutos = tk.IntVar(value=1)
    tk.Spinbox(root, from_=1, to=120, textvariable=var_minutos, width=10).grid(row=7, column=1, pady=8)

    def iniciar():
        try:
            config['Verde_N'] = var_verde_n.get()
            config['Verde_O'] = var_verde_o.get()
            config['Amarillo'] = var_amarillo.get()
            config['Lambda_N'] = var_lambda_n.get()
            config['Lambda_O'] = var_lambda_o.get()
            config['Seed'] = var_seed.get()
            config['Modo_Headless'] = var_headless.get()
            config['Minutos'] = var_minutos.get()
            
            if config['Verde_N'] <= 0 or config['Verde_O'] <= 0 or config['Amarillo'] <= 0:
                messagebox.showerror("Error", "Los tiempos del semáforo deben ser mayores a 0")
                return
                
            root.destroy()
        except ValueError:
            messagebox.showerror("Error", "Valores inválidos")

    tk.Button(root, text="INICIAR SIMULACIÓN", bg="lightgreen", font=("Arial", 12, "bold"), command=iniciar).grid(row=8, column=0, columnspan=2, pady=20)

    root.protocol("WM_DELETE_WINDOW", lambda: root.destroy())
    root.mainloop()
    
    if not config:
        exit(0)
        
    return config

pygame.font.init()
fuente = pygame.font.SysFont("arial", 18, bold=True)
fuente_gigante = pygame.font.SysFont("arial", 40, bold=True)

# =====================================================================
# RENDERIZADO VISUAL
# =====================================================================

def dibujar_entorno(pantalla, estado_semaforo):
    """
    Dibuja el asfalto, las líneas violetas y los faros del semáforo.
    """
    # 1. Asfalto (Norte-Sur y Oeste-Este)
    pygame.draw.rect(pantalla, COLOR_CALLE, (CENTRO_X - ANCHO_CALLE//2, 0, ANCHO_CALLE, ALTO)) 
    pygame.draw.rect(pantalla, COLOR_CALLE, (0, CENTRO_Y - ANCHO_CALLE//2, ANCHO, ANCHO_CALLE)) 
    pygame.draw.rect(pantalla, COLOR_CALLE, (CENTRO_X - ANCHO_CALLE//2, CENTRO_Y - ANCHO_CALLE//2, ANCHO_CALLE, ANCHO_CALLE))

    # 2. Líneas de detención (Color violeta)
    # Línea Norte
    pygame.draw.line(pantalla, COLOR_LINEA_FRENO, (CENTRO_X - ANCHO_CALLE//2, CENTRO_Y - ANCHO_CALLE//2), (CENTRO_X + ANCHO_CALLE//2, CENTRO_Y - ANCHO_CALLE//2), 4)
    # Línea Oeste
    pygame.draw.line(pantalla, COLOR_LINEA_FRENO, (CENTRO_X - ANCHO_CALLE//2, CENTRO_Y - ANCHO_CALLE//2), (CENTRO_X - ANCHO_CALLE//2, CENTRO_Y + ANCHO_CALLE//2), 4)

    # 3. Lógica de colores de los faros
    if estado_semaforo == 'N_VERDE':
        color_norte = (0, 255, 0)
        color_oeste = (255, 0, 0)
    elif estado_semaforo == 'O_VERDE':
        color_norte = (255, 0, 0)
        color_oeste = (0, 255, 0)
    elif estado_semaforo == 'N_AMARILLO' or estado_semaforo == 'O_AMARILLO':
        color_norte = (255, 255, 0)
        color_oeste = (255, 255, 0)
    else:
        color_norte = (255, 0, 0)
        color_oeste = (255, 0, 0)

    # 4. Dibujar círculos de luz en las esquinas
    pygame.draw.circle(pantalla, color_norte, (CENTRO_X + ANCHO_CALLE, CENTRO_Y - ANCHO_CALLE), 15) 
    pygame.draw.circle(pantalla, color_oeste, (CENTRO_X - ANCHO_CALLE, CENTRO_Y + ANCHO_CALLE), 15) 


def dibujar_panel_telemetria(pantalla, estado_semaforo, total_cruzaron, penalidad_total, demora_acumulada, tiempo_simulacion, autos_norte, autos_oeste, lambda_n, lambda_o):
    """
    Dibuja el recuadro negro semi-transparente con las variables en vivo.
    """
    fondo_hud = pygame.Surface((340, 410))
    fondo_hud.set_alpha(210)
    fondo_hud.fill((0, 0, 0))
    pantalla.blit(fondo_hud, (10, 10))

    textos_a_mostrar = [
        "--- MÉTRICAS (Estadísticas) ---",
        f"Tiempo Simulación: {tiempo_simulacion:.1f} s",
        f"Fase Actual: {estado_semaforo}",
        f"Autos Cruzados: {total_cruzaron} veh",
        f"Penalty Score: {penalidad_total:.1f} s",
        f"Demora Acum.: {demora_acumulada:.1f} s",
        "--- ESTADOS (Variables x) ---",
        f"x_1 (Norte): {autos_norte} veh",
        f"x_2 (Oeste): {autos_oeste} veh",
        "--- PARÁMETROS POISSON ---",
        f"Norte (Flechas ↑/↓): {lambda_n:.3f}",
        f"Oeste (Flechas →/←): {lambda_o:.3f}",
        "--- CONTROLES ---",
        "Pausar/Reanudar: ESPACIO"
    ]

    for indice, linea_texto in enumerate(textos_a_mostrar):
        # Asignar colores específicos según la línea
        if "Score" in linea_texto:
            color_texto = (255, 255, 0)
        elif "Autos Cruzados" in linea_texto:
            color_texto = (100, 255, 100)
        elif "Flechas" in linea_texto or "ESPACIO" in linea_texto:
            color_texto = (200, 200, 255)
        else:
            color_texto = (255, 255, 255)
            
        texto_renderizado = fuente.render(linea_texto, True, color_texto)
        pantalla.blit(texto_renderizado, (20, 20 + indice * 26))


def dibujar_pantalla_pausa(pantalla):
    superficie_pausa = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
    superficie_pausa.fill((0, 0, 0, 128))
    
    texto_pausa = fuente_gigante.render("SIMULACIÓN PAUSADA", True, (255, 255, 255))
    rect_texto = texto_pausa.get_rect()
    rect_texto.center = (ANCHO / 2, ALTO / 2)
    pantalla.blit(texto_pausa, rect_texto)