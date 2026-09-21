import pygame
import tkinter as tk
from tkinter import messagebox
from configuracion import *

# =====================================================================
# MENÚ TKINTER DE CONFIGURACIÓN
# =====================================================================
def abrir_menu_configuracion():
    root = tk.Tk()
    root.title("Lanzador - MPC 1")
    root.geometry("380x520")
    root.eval('tk::PlaceWindow . center')
    
    config = {}

    # --- Lambdas ---
    tk.Label(root, text="Lambda Norte (tráfico):").grid(row=0, column=0, padx=10, pady=8, sticky='e')
    var_lambda_n = tk.DoubleVar(value=0.015)
    tk.Entry(root, textvariable=var_lambda_n, width=12).grid(row=0, column=1, pady=8)

    tk.Label(root, text="Lambda Oeste (tráfico):").grid(row=1, column=0, padx=10, pady=8, sticky='e')
    var_lambda_o = tk.DoubleVar(value=0.015)
    tk.Entry(root, textvariable=var_lambda_o, width=12).grid(row=1, column=1, pady=8)

    # --- Pesos ---
    tk.Label(root, text="Peso Q Norte:").grid(row=2, column=0, padx=10, pady=8, sticky='e')
    var_q_n = tk.DoubleVar(value=0.5)
    tk.Entry(root, textvariable=var_q_n, width=12).grid(row=2, column=1, pady=8)

    tk.Label(root, text="Peso Q Oeste:").grid(row=3, column=0, padx=10, pady=8, sticky='e')
    var_q_o = tk.DoubleVar(value=0.5)
    tk.Entry(root, textvariable=var_q_o, width=12).grid(row=3, column=1, pady=8)
    
    tk.Label(root, text="Peso R:").grid(row=4, column=0, padx=10, pady=8, sticky='e')
    var_r = tk.DoubleVar(value=0.5)
    tk.Entry(root, textvariable=var_r, width=12).grid(row=4, column=1, pady=8)

    # --- Horizonte ---
    tk.Label(root, text="Horizonte de Predicción:").grid(row=5, column=0, padx=10, pady=8, sticky='e')
    var_horizonte = tk.IntVar(value=6)
    tk.Spinbox(root, from_=1, to=10, textvariable=var_horizonte, width=10).grid(row=5, column=1, pady=8)

    # --- Seed ---
    tk.Label(root, text="Semilla (Seed):").grid(row=6, column=0, padx=10, pady=8, sticky='e')
    var_seed = tk.IntVar(value=42)
    tk.Entry(root, textvariable=var_seed, width=12).grid(row=6, column=1, pady=8)

    # --- Headless ---
    var_headless = tk.BooleanVar(value=False)
    tk.Checkbutton(root, text="Correr simulación en segundo plano (Headless)", variable=var_headless).grid(row=7, column=0, columnspan=2, pady=8)

    tk.Label(root, text="Tiempo Headless (min):").grid(row=8, column=0, padx=10, pady=8, sticky='e')
    var_minutos = tk.IntVar(value=1)
    tk.Spinbox(root, from_=1, to=120, textvariable=var_minutos, width=10).grid(row=8, column=1, pady=8)

    def iniciar():
        try:
            config['Lambda_N'] = var_lambda_n.get()
            config['Lambda_O'] = var_lambda_o.get()
            config['Peso_Q_N'] = var_q_n.get()
            config['Peso_Q_O'] = var_q_o.get()
            config['Peso_R'] = var_r.get()
            config['Horizonte'] = var_horizonte.get()
            config['Seed'] = var_seed.get()
            config['Modo_Headless'] = var_headless.get()
            config['Minutos'] = var_minutos.get()
            
            root.destroy()
        except ValueError:
            messagebox.showerror("Error", "Valores inválidos")

    tk.Button(root, text="INICIAR SIMULACIÓN", bg="lightblue", font=("Arial", 12, "bold"), command=iniciar).grid(row=9, column=0, columnspan=2, pady=20)

    root.protocol("WM_DELETE_WINDOW", lambda: root.destroy())
    root.mainloop()
    
    if not config:
        exit(0)
        
    return config

pygame.font.init()
fuente = pygame.font.SysFont("arial", 17, bold=True)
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
    if estado_semaforo == 'N_VERDE':
        color_n = (0, 255, 0)
        color_o = (255, 0, 0)
    elif estado_semaforo == 'O_VERDE':
        color_n = (255, 0, 0)
        color_o = (0, 255, 0)
    else: # CAMBIANDO_AMARILLO
        color_n = (255, 255, 0)
        color_o = (255, 255, 0)

    # 4. Dibujar círculos
    pygame.draw.circle(pantalla, color_n, (CENTRO_X + ANCHO_CALLE, CENTRO_Y - ANCHO_CALLE), 15) 
    pygame.draw.circle(pantalla, color_o, (CENTRO_X - ANCHO_CALLE, CENTRO_Y + ANCHO_CALLE), 15) 


def dibujar_panel_telemetria(pantalla, estado_semaforo, total_cruzaron, penalidad_total, demora_acumulada,
                             tiempo_simulacion, costo_proyectado, horizonte, autos_n, autos_o, lambda_n, lambda_o):
    
    fondo_hud = pygame.Surface((320, 470))
    fondo_hud.set_alpha(220)
    fondo_hud.fill((0, 0, 0))
    pantalla.blit(fondo_hud, (10, 10))

    textos_a_mostrar = [
        "--- MÉTRICAS GLOBALES ---",
        f"Tiempo Simulación: {tiempo_simulacion:.1f} s",
        f"Estado Físico: {estado_semaforo}",
        f"Volumen Cruzado: {total_cruzaron} veh",
        f"Penalty Total: {penalidad_total:.1f} s",
        f"Demora Acum.: {demora_acumulada:.1f} s",
        "--- CONTROLADOR MPC ---",
        f"Horizonte (Np): {horizonte} intervalos",
        f"Costo Proyectado (J): {costo_proyectado:.2f}",
        f"Variables x (Norte, Oeste): [{autos_n}, {autos_o}]",
        "--- PERTURBACIONES (d) ---",
        f"λ_N (Flechas ↑/↓): {lambda_n:.3f}",
        f"λ_W (Flechas →/←): {lambda_o:.3f}",
        "--- CONTROLES ---",
        "Pausar/Reanudar: ESPACIO"
    ]

    for indice, linea_texto in enumerate(textos_a_mostrar):
        if "Costo" in linea_texto or "Penalty" in linea_texto:
            color_texto = (255, 255, 0)
        elif "MPC" in linea_texto:
            color_texto = (0, 255, 255)
        else:
            color_texto = (255, 255, 255)
            
        texto_renderizado = fuente.render(linea_texto, True, color_texto)
        pantalla.blit(texto_renderizado, (20, 20 + indice * 26))


def dibujar_pantalla_pausa(pantalla):
    superficie_pausa = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
    superficie_pausa.fill((0, 0, 0, 128))
    
    texto_pausa = fuente_gigante.render("MPC PAUSADO", True, (255, 255, 255))
    rect_texto = texto_pausa.get_rect()
    rect_texto.center = (ANCHO / 2, ALTO / 2)
    pantalla.blit(texto_pausa, rect_texto)