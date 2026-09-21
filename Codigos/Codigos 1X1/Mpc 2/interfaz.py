import pygame
import tkinter as tk
from tkinter import ttk, messagebox
from configuracion import *

# =====================================================================
# MENÚ TKINTER DE CONFIGURACIÓN
# =====================================================================
def abrir_menu_configuracion():
    root = tk.Tk()
    root.title("Lanzador - MPC 2 (Adaptativo)")
    root.geometry("450x650")
    root.eval('tk::PlaceWindow . center')
    
    config = {}

    # Frame principal con scrollbar si es necesario
    main_frame = tk.Frame(root)
    main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    # --- Lambdas y Seed ---
    tk.Label(main_frame, text="Lambda Norte:").grid(row=0, column=0, sticky='e', pady=2)
    var_lambda_n = tk.DoubleVar(value=0.015)
    tk.Entry(main_frame, textvariable=var_lambda_n, width=8).grid(row=0, column=1, pady=2)

    tk.Label(main_frame, text="Lambda Oeste:").grid(row=0, column=2, sticky='e', pady=2)
    var_lambda_o = tk.DoubleVar(value=0.015)
    tk.Entry(main_frame, textvariable=var_lambda_o, width=8).grid(row=0, column=3, pady=2)

    tk.Label(main_frame, text="Seed:").grid(row=1, column=0, sticky='e', pady=2)
    var_seed = tk.IntVar(value=42)
    tk.Entry(main_frame, textvariable=var_seed, width=8).grid(row=1, column=1, pady=2)

    tk.Label(main_frame, text="Horizonte (Np):").grid(row=1, column=2, sticky='e', pady=2)
    var_horizonte = tk.IntVar(value=6)
    tk.Spinbox(main_frame, from_=1, to=10, textvariable=var_horizonte, width=8).grid(row=1, column=3, pady=2)

    # --- Umbrales ---
    ttk.Separator(main_frame, orient='horizontal').grid(row=2, column=0, columnspan=4, sticky='ew', pady=10)
    tk.Label(main_frame, text="Umbral X (Límite Int. 1):").grid(row=3, column=0, columnspan=2, sticky='e', pady=2)
    var_ux = tk.IntVar(value=5)
    tk.Entry(main_frame, textvariable=var_ux, width=8).grid(row=3, column=2, pady=2)

    tk.Label(main_frame, text="Umbral Y (Límite Int. 2):").grid(row=4, column=0, columnspan=2, sticky='e', pady=2)
    var_uy = tk.IntVar(value=10)
    tk.Entry(main_frame, textvariable=var_uy, width=8).grid(row=4, column=2, pady=2)

    # --- Intervalo 1 ---
    ttk.Separator(main_frame, orient='horizontal').grid(row=5, column=0, columnspan=4, sticky='ew', pady=5)
    tk.Label(main_frame, text="Intervalo 1 (0 a X-1)", font=("Arial", 10, "bold")).grid(row=6, column=0, columnspan=4)
    
    tk.Label(main_frame, text="Q_N 1:").grid(row=7, column=0, sticky='e')
    var_qn1 = tk.DoubleVar(value=1.0)
    tk.Entry(main_frame, textvariable=var_qn1, width=8).grid(row=7, column=1)

    tk.Label(main_frame, text="Q_O 1:").grid(row=7, column=2, sticky='e')
    var_qo1 = tk.DoubleVar(value=1.0)
    tk.Entry(main_frame, textvariable=var_qo1, width=8).grid(row=7, column=3)

    tk.Label(main_frame, text="R 1:").grid(row=8, column=0, sticky='e')
    var_r1 = tk.DoubleVar(value=0.1)
    tk.Entry(main_frame, textvariable=var_r1, width=8).grid(row=8, column=1)

    # --- Intervalo 2 ---
    ttk.Separator(main_frame, orient='horizontal').grid(row=9, column=0, columnspan=4, sticky='ew', pady=5)
    tk.Label(main_frame, text="Intervalo 2 (X a Y-1)", font=("Arial", 10, "bold")).grid(row=10, column=0, columnspan=4)
    
    tk.Label(main_frame, text="Q_N 2:").grid(row=11, column=0, sticky='e')
    var_qn2 = tk.DoubleVar(value=0.5)
    tk.Entry(main_frame, textvariable=var_qn2, width=8).grid(row=11, column=1)

    tk.Label(main_frame, text="Q_O 2:").grid(row=11, column=2, sticky='e')
    var_qo2 = tk.DoubleVar(value=0.5)
    tk.Entry(main_frame, textvariable=var_qo2, width=8).grid(row=11, column=3)

    tk.Label(main_frame, text="R 2:").grid(row=12, column=0, sticky='e')
    var_r2 = tk.DoubleVar(value=0.5)
    tk.Entry(main_frame, textvariable=var_r2, width=8).grid(row=12, column=1)

    # --- Intervalo 3 ---
    ttk.Separator(main_frame, orient='horizontal').grid(row=13, column=0, columnspan=4, sticky='ew', pady=5)
    tk.Label(main_frame, text="Intervalo 3 (>= Y)", font=("Arial", 10, "bold")).grid(row=14, column=0, columnspan=4)
    
    tk.Label(main_frame, text="Q_N 3:").grid(row=15, column=0, sticky='e')
    var_qn3 = tk.DoubleVar(value=0.1)
    tk.Entry(main_frame, textvariable=var_qn3, width=8).grid(row=15, column=1)

    tk.Label(main_frame, text="Q_O 3:").grid(row=15, column=2, sticky='e')
    var_qo3 = tk.DoubleVar(value=0.1)
    tk.Entry(main_frame, textvariable=var_qo3, width=8).grid(row=15, column=3)

    tk.Label(main_frame, text="R 3:").grid(row=16, column=0, sticky='e')
    var_r3 = tk.DoubleVar(value=1.0)
    tk.Entry(main_frame, textvariable=var_r3, width=8).grid(row=16, column=1)

    # --- Headless ---
    ttk.Separator(main_frame, orient='horizontal').grid(row=17, column=0, columnspan=4, sticky='ew', pady=10)
    var_headless = tk.BooleanVar(value=False)
    tk.Checkbutton(main_frame, text="Correr simulación Headless", variable=var_headless).grid(row=18, column=0, columnspan=4)

    tk.Label(main_frame, text="Tiempo Headless (min):").grid(row=19, column=0, columnspan=2, sticky='e')
    var_minutos = tk.IntVar(value=1)
    tk.Spinbox(main_frame, from_=1, to=120, textvariable=var_minutos, width=8).grid(row=19, column=2)

    def iniciar():
        try:
            config['Lambda_N'] = var_lambda_n.get()
            config['Lambda_O'] = var_lambda_o.get()
            config['Seed'] = var_seed.get()
            config['Horizonte'] = var_horizonte.get()
            config['Modo_Headless'] = var_headless.get()
            config['Minutos'] = var_minutos.get()
            
            # Parametrización adaptativa
            config['mpc_params'] = {
                'umbral_x': var_ux.get(),
                'umbral_y': var_uy.get(),
                'Q_N_1': var_qn1.get(),
                'Q_O_1': var_qo1.get(),
                'R_1': var_r1.get(),
                'Q_N_2': var_qn2.get(),
                'Q_O_2': var_qo2.get(),
                'R_2': var_r2.get(),
                'Q_N_3': var_qn3.get(),
                'Q_O_3': var_qo3.get(),
                'R_3': var_r3.get()
            }
            
            if var_ux.get() >= var_uy.get():
                messagebox.showerror("Error", "El Umbral X debe ser menor al Umbral Y")
                return
                
            root.destroy()
        except ValueError:
            messagebox.showerror("Error", "Valores numéricos inválidos")

    tk.Button(root, text="INICIAR SIMULACIÓN", bg="lightblue", font=("Arial", 12, "bold"), command=iniciar).pack(pady=10)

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
    pygame.draw.rect(pantalla, COLOR_CALLE, (CENTRO_X - ANCHO_CALLE//2, 0, ANCHO_CALLE, ALTO)) 
    pygame.draw.rect(pantalla, COLOR_CALLE, (0, CENTRO_Y - ANCHO_CALLE//2, ANCHO, ANCHO_CALLE)) 
    pygame.draw.rect(pantalla, COLOR_CALLE, (CENTRO_X - ANCHO_CALLE//2, CENTRO_Y - ANCHO_CALLE//2, ANCHO_CALLE, ANCHO_CALLE))

    pygame.draw.line(pantalla, COLOR_LINEA_FRENO, (CENTRO_X - ANCHO_CALLE//2, CENTRO_Y - ANCHO_CALLE//2), (CENTRO_X + ANCHO_CALLE//2, CENTRO_Y - ANCHO_CALLE//2), 4)
    pygame.draw.line(pantalla, COLOR_LINEA_FRENO, (CENTRO_X - ANCHO_CALLE//2, CENTRO_Y - ANCHO_CALLE//2), (CENTRO_X - ANCHO_CALLE//2, CENTRO_Y + ANCHO_CALLE//2), 4)

    if estado_semaforo == 'N_VERDE':
        color_n, color_o = (0, 255, 0), (255, 0, 0)
    elif estado_semaforo == 'O_VERDE':
        color_n, color_o = (255, 0, 0), (0, 255, 0)
    else:
        color_n, color_o = (255, 255, 0), (255, 255, 0)

    pygame.draw.circle(pantalla, color_n, (CENTRO_X + ANCHO_CALLE, CENTRO_Y - ANCHO_CALLE), 15) 
    pygame.draw.circle(pantalla, color_o, (CENTRO_X - ANCHO_CALLE, CENTRO_Y + ANCHO_CALLE), 15) 


def dibujar_panel_telemetria(pantalla, estado_semaforo, total_cruzaron, penalidad_total, demora_acumulada,
                             tiempo_simulacion, horizonte, peso_qn, peso_qo, peso_r, costo_j, autos_n, autos_o, lambda_n, lambda_o):
    
    fondo_hud = pygame.Surface((340, 480))
    fondo_hud.set_alpha(220)
    fondo_hud.fill((0, 0, 0))
    pantalla.blit(fondo_hud, (10, 10))

    textos_a_mostrar = [
        f"--- MÉTRICAS GLOBALES ---",
        f"Tiempo Simulación: {tiempo_simulacion:.1f} s",
        f"Estado Físico: {estado_semaforo}",
        f"Volumen Cruzado: {total_cruzaron} veh",
        f"Penalty Total: {penalidad_total:.1f} s",
        f"Demora Acum.: {demora_acumulada:.1f} s",
        f"--- MPC ADAPTATIVO (Np: {horizonte}) ---",
        f"Peso QN: {peso_qn:.2f} | Peso QO: {peso_qo:.2f}",
        f"Peso R (Cambio): {peso_r:.2f}",
        f"Costo Proyectado (J): {costo_j:.2f}",
        f"Variables x (Norte, Oeste): [{autos_n}, {autos_o}]",
        f"--- PERTURBACIONES (d) ---",
        f"λ_N (Flechas ↑/↓): {lambda_n:.3f}",
        f"λ_O (Flechas →/←): {lambda_o:.3f}",
        "--- CONTROLES ---",
        "Pausar/Reanudar: ESPACIO"
    ]

    for indice, linea_texto in enumerate(textos_a_mostrar):
        if "Peso" in linea_texto or "Penalty" in linea_texto:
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