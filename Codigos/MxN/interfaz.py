import pygame
import configuracion
import tkinter as tk
from tkinter import ttk, messagebox

# =====================================================================
# MENÚ TKINTER DE CONFIGURACIÓN
# =====================================================================
def abrir_menu_configuracion():
    root = tk.Tk()
    root.title("Lanzador Gemelo Digital MxN")
    root.geometry("400x640")
    root.eval('tk::PlaceWindow . center')
    
    config = {}

    tk.Label(root, text="Calles Verticales (M):").grid(row=0, column=0, padx=10, pady=10, sticky='e')
    var_m = tk.IntVar(value=3)
    tk.Spinbox(root, from_=1, to=10, textvariable=var_m, width=10).grid(row=0, column=1, pady=10)

    tk.Label(root, text="Calles Horizontales (N):").grid(row=1, column=0, padx=10, pady=10, sticky='e')
    var_n = tk.IntVar(value=2)
    tk.Spinbox(root, from_=1, to=10, textvariable=var_n, width=10).grid(row=1, column=1, pady=10)

    tk.Label(root, text="Semilla (Seed):").grid(row=2, column=0, padx=10, pady=10, sticky='e')
    var_seed = tk.IntVar(value=42)
    tk.Entry(root, textvariable=var_seed, width=12).grid(row=2, column=1, pady=10)

    tk.Label(root, text="Controlador:").grid(row=3, column=0, padx=10, pady=10, sticky='e')
    var_alg = tk.StringVar(value="Anti-Embotellamiento")
    cb_alg = ttk.Combobox(root, textvariable=var_alg, values=["Anti-Embotellamiento", "Timers Fijos"], state="readonly")
    cb_alg.grid(row=3, column=1, pady=10)

    tk.Label(root, text="Verde Vertical (s):").grid(row=4, column=0, padx=10, pady=5, sticky='e')
    var_verde_v = tk.IntVar(value=5)
    ent_verde_v = tk.Entry(root, textvariable=var_verde_v, width=12)
    ent_verde_v.grid(row=4, column=1, pady=5)
    
    tk.Label(root, text="Verde Horizontal (s):").grid(row=5, column=0, padx=10, pady=5, sticky='e')
    var_verde_h = tk.IntVar(value=5)
    ent_verde_h = tk.Entry(root, textvariable=var_verde_h, width=12)
    ent_verde_h.grid(row=5, column=1, pady=5)
    
    tk.Label(root, text="Amarillo Global (s):").grid(row=6, column=0, padx=10, pady=5, sticky='e')
    var_amarillo = tk.IntVar(value=2)
    tk.Entry(root, textvariable=var_amarillo, width=12).grid(row=6, column=1, pady=5)
    
    tk.Label(root, text="Velocidad (1x = Realista):").grid(row=7, column=0, padx=10, pady=10, sticky='e')
    var_vel = tk.DoubleVar(value=1.0)
    scl_vel = tk.Scale(root, variable=var_vel, from_=1.0, to=1.0, resolution=0.1, orient=tk.HORIZONTAL)
    scl_vel.grid(row=7, column=1, pady=5)
    
    tk.Label(root, text="Lambda Inicial (Tráfico):").grid(row=8, column=0, padx=10, pady=10, sticky='e')
    var_lambda = tk.DoubleVar(value=0.010)
    tk.Entry(root, textvariable=var_lambda, width=12).grid(row=8, column=1, pady=10)
    
    tk.Label(root, text="Tiempo Headless (Minutos):").grid(row=9, column=0, padx=10, pady=10, sticky='e')
    var_mins = tk.IntVar(value=15)
    tk.Spinbox(root, from_=1, to=120, textvariable=var_mins, width=10).grid(row=9, column=1, pady=10)
    
    var_headless = tk.BooleanVar(value=True)
    tk.Checkbutton(root, text="Ejecutar benchmarking Headless", variable=var_headless).grid(row=10, column=0, columnspan=2, pady=5)
    
    lbl_tiempo_est = tk.Label(root, text="Tiempo estimado Headless: ~0 seg", fg="blue")
    lbl_tiempo_est.grid(row=11, column=0, columnspan=2)
    
    def actualizar_estado(*args):
        try:
            m = var_m.get()
            n = var_n.get()
            mins = var_mins.get()
            
            # Restaurar cálculo de límite de velocidad
            s = min(250.0, 800.0 / (m + 1), 900.0 / (n + 1))
            f = s / 250.0
            max_mult = 1.0 / f
            scl_vel.config(to=max_mult)
            if var_vel.get() > max_mult:
                var_vel.set(max_mult)
            
            # Estimación realista: la matemática es O(N^2) con los autos.
            # Mallas grandes generan atascos que elevan exponencialmente el tiempo.
            factor_escala = (m * n / 10.0) ** 2.5
            estimado_seg = int(factor_escala * (mins ** 1.2) * 2.0)
            if estimado_seg < 1: estimado_seg = 1
            
            if estimado_seg > 60:
                minutos_est = estimado_seg // 60
                seg_est = estimado_seg % 60
                texto_est = f"~{minutos_est} min {seg_est} seg"
            else:
                texto_est = f"~{estimado_seg} seg"
                
            if var_headless.get():
                lbl_tiempo_est.config(text=f"Tiempo estimado Headless: {texto_est}", fg="blue")
            else:
                lbl_tiempo_est.config(text="Headless desactivado", fg="gray")
        except Exception:
            pass
            
    var_m.trace_add("write", actualizar_estado)
    var_n.trace_add("write", actualizar_estado)
    var_mins.trace_add("write", actualizar_estado)
    var_headless.trace_add("write", actualizar_estado)
    
    actualizar_estado()
    
    def on_alg_change(event):
        if var_alg.get() == "Timers Fijos":
            ent_verde_v.config(state="normal")
            ent_verde_h.config(state="normal")
        else:
            ent_verde_v.config(state="disabled")
            ent_verde_h.config(state="disabled")
            
    cb_alg.bind("<<ComboboxSelected>>", on_alg_change)
    on_alg_change(None)

    def iniciar():
        try:
            config['M'] = var_m.get()
            config['N'] = var_n.get()
            config['Seed'] = var_seed.get()
            config['Algoritmo'] = var_alg.get()
            config['Verde_V'] = var_verde_v.get()
            config['Verde_H'] = var_verde_h.get()
            config['Amarillo'] = var_amarillo.get()
            config['Velocidad'] = var_vel.get()
            config['Lambda'] = var_lambda.get()
            config['Minutos'] = var_mins.get()
            config['Modo_Headless'] = var_headless.get()
            
            if not (1 <= config['M'] <= 10) or not (1 <= config['N'] <= 10):
                messagebox.showerror("Error", "M y N deben estar entre 1 y 10")
                return
                
            root.destroy()
        except ValueError:
            messagebox.showerror("Error", "Valores inválidos")

    tk.Button(root, text="INICIAR SIMULACIÓN", bg="lightgreen", font=("Arial", 12, "bold"), command=iniciar).grid(row=12, column=0, columnspan=2, pady=15)
    
    root.protocol("WM_DELETE_WINDOW", lambda: root.destroy())
    root.mainloop()
    
    if not config:
        exit(0) # El usuario cerró la ventana sin iniciar
        
    return config

# =====================================================================
# ELEMENTOS UI PYGAME
# =====================================================================
pygame.font.init()
fuente = pygame.font.SysFont("consolas", 14)
fuente_btn = pygame.font.SysFont("consolas", 18, bold=True)

class Boton:
    def __init__(self, x, y, ancho, alto, texto, color):
        self.rect = pygame.Rect(x, y, ancho, alto)
        self.texto = texto
        self.color = color

    def dibujar(self, superficie):
        pygame.draw.rect(superficie, self.color, self.rect)
        pygame.draw.rect(superficie, (255, 255, 255), self.rect, 2)
        txt_surface = fuente_btn.render(self.texto, True, (0, 0, 0))
        superficie.blit(txt_surface, (self.rect.x + (self.rect.width - txt_surface.get_width()) // 2, 
                                      self.rect.y + (self.rect.height - txt_surface.get_height()) // 2))

    def fue_clickeado(self, pos_mouse):
        return self.rect.collidepoint(pos_mouse)

def dibujar_red_vial(pantalla, estados_semaforos):
    for x in configuracion.CALLES_V:
        pygame.draw.rect(pantalla, configuracion.COLOR_CALLE, (x, 0, configuracion.ANCHO_CARRIL, configuracion.ALTO))
        
    for y in configuracion.CALLES_H:
        pygame.draw.rect(pantalla, configuracion.COLOR_CALLE, (configuracion.HUD_WIDTH, y, configuracion.ANCHO - configuracion.HUD_WIDTH - configuracion.HUD_RIGHT_WIDTH, configuracion.ANCHO_CARRIL))

    for j, y in enumerate(configuracion.CALLES_H):
        for i, x in enumerate(configuracion.CALLES_V):
            # Líneas blancas
            pygame.draw.line(pantalla, configuracion.COLOR_LINEA_FRENO, (x, y - 4), (x + configuracion.ANCHO_CARRIL, y - 4), 3)
            pygame.draw.line(pantalla, configuracion.COLOR_LINEA_FRENO, (x - 4, y), (x - 4, y + configuracion.ANCHO_CARRIL), 3)
            
            estado = estados_semaforos[j][i]['estado']
            
            color_v = (255, 0, 0)
            if estado == 'V_VERDE': color_v = (0, 255, 0)
            elif estado == 'V_AMARILLO': color_v = (255, 255, 0)
                
            color_h = (255, 0, 0)
            if estado == 'H_VERDE': color_h = (0, 255, 0)
            elif estado == 'H_AMARILLO': color_h = (255, 255, 0)

            v_x = x + configuracion.ANCHO_CARRIL // 2
            v_y = y - 10
            h_x = x - 10
            h_y = y + configuracion.ANCHO_CARRIL // 2
            
            pygame.draw.circle(pantalla, color_v, (v_x, v_y), max(2, int(6 * (configuracion.ANCHO_CARRIL / 40.0)))) 
            pygame.draw.circle(pantalla, color_h, (h_x, h_y), max(2, int(6 * (configuracion.ANCHO_CARRIL / 40.0))))

def dibujar_panel_izquierdo(pantalla, lambdas_v, lambdas_h, btn_v_subir, btn_v_bajar, btn_h_subir, btn_h_bajar, cantidad_autos, autos_pasaron, demora_total, bloqueos, alg, btn_pausa, frames_actuales):
    fondo_hud = pygame.Surface((300, configuracion.ALTO))
    fondo_hud.fill((15, 15, 15))
    pantalla.blit(fondo_hud, (0, 0))
    pos_y = 20

    titulo_v = fuente.render(f"--- INYECCIÓN VERTICAL ---", True, (255, 255, 0))
    pantalla.blit(titulo_v, (20, pos_y))
    pos_y += 25
    
    for i in range(len(lambdas_v)):
        texto_v = fuente.render(f"Calle V{i+1}: {lambdas_v[i]:.3f}", True, (200, 255, 200))
        pantalla.blit(texto_v, (20, pos_y))
        btn_v_subir[i].dibujar(pantalla)
        btn_v_bajar[i].dibujar(pantalla)
        pos_y += 26

    pos_y += 10
    titulo_h = fuente.render(f"--- INYECCIÓN HORIZONTAL ---", True, (255, 255, 0))
    pantalla.blit(titulo_h, (20, pos_y))
    pos_y += 25

    for i in range(len(lambdas_h)):
        texto_h = fuente.render(f"Calle H{i+1}: {lambdas_h[i]:.3f}", True, (200, 255, 200))
        pantalla.blit(texto_h, (20, pos_y))
        btn_h_subir[i].dibujar(pantalla)
        btn_h_bajar[i].dibujar(pantalla)
        pos_y += 26

    pos_y += 20
    pygame.draw.line(pantalla, (100,100,100), (20, pos_y), (280, pos_y))
    pos_y += 15
    
    segundos_totales = int(frames_actuales / configuracion.FPS)
    mm = segundos_totales // 60
    ss = segundos_totales % 60

    pantalla.blit(fuente.render(f"Algoritmo: {alg}", True, (200,200,255)), (20, pos_y))
    pantalla.blit(fuente.render(f"Tiempo Sim: {mm:02d}:{ss:02d}", True, (255,255,255)), (20, pos_y + 25))
    pantalla.blit(fuente.render(f"Autos Activos: {cantidad_autos}", True, (255,255,255)), (20, pos_y + 50))
    pantalla.blit(fuente.render(f"Autos Pasaron: {autos_pasaron}", True, (100,255,100)), (20, pos_y + 75))
    pantalla.blit(fuente.render(f"Demora Acumulada: {demora_total:.0f} s", True, (255,100,100)), (20, pos_y + 100))
    pantalla.blit(fuente.render(f"Embotellamiento T: {bloqueos:.0f} s", True, (255,255,100)), (20, pos_y + 125))
    
    # Dibujar botón pausa
    btn_pausa.rect.y = pos_y + 160
    btn_pausa.dibujar(pantalla)

def dibujar_matrices(pantalla, X_v, X_h, estados_semaforos, M, N):
    fuente_matriz = pygame.font.SysFont("consolas", 14)
    
    ancho_panel = configuracion.HUD_RIGHT_WIDTH
    alto_panel = configuracion.ALTO
    
    fondo = pygame.Surface((ancho_panel, alto_panel))
    fondo.fill((15, 15, 15))
    
    pos_x = configuracion.ANCHO - ancho_panel
    pos_y = 0
    
    pantalla.blit(fondo, (pos_x, pos_y))
    
    current_y = pos_y + 20
    
    def dibujar_matriz(titulo, matriz, current_y, color):
        pantalla.blit(fuente_btn.render(titulo, True, color), (pos_x + 15, current_y))
        current_y += 25
        for fila in matriz:
            texto = "[ " + " ".join([f"{val:2}" if isinstance(val, str) else f"{val:2d}" for val in fila]) + " ]"
            pantalla.blit(fuente_matriz.render(texto, True, (255, 255, 255)), (pos_x + 15, current_y))
            current_y += 18
        return current_y + 15
        
    # X_v
    current_y = dibujar_matriz("Matriz X_v (Dens. Vert)", X_v, current_y, (150, 255, 150))
    
    # X_h
    current_y = dibujar_matriz("Matriz X_h (Dens. Horz)", X_h, current_y, (150, 255, 150))
    
    # E_v (Embotellamiento Vertical) - Solo de fila 1 a N-1
    if N > 1:
        E_v_matrix = []
        for j in range(1, N):
            fila_e = []
            for i in range(M):
                fila_e.append(estados_semaforos[j][i].get('E_v', 0))
            E_v_matrix.append(fila_e)
        current_y = dibujar_matriz("Matriz E_v (Embot. Vert)", E_v_matrix, current_y, (255, 150, 150))
    else:
        current_y = dibujar_matriz("Matriz E_v (Embot. Vert)", [["-"] * M], current_y, (255, 150, 150))
    
    # E_h (Embotellamiento Horizontal) - Solo de columna 1 a M-1
    if M > 1:
        E_h_matrix = []
        for j in range(N):
            fila_e = []
            for i in range(1, M):
                fila_e.append(estados_semaforos[j][i].get('E_h', 0))
            E_h_matrix.append(fila_e)
        dibujar_matriz("Matriz E_h (Embot. Horz)", E_h_matrix, current_y, (255, 150, 150))
    else:
        dibujar_matriz("Matriz E_h (Embot. Horz)", [["-"]] * N, current_y, (255, 150, 150))
