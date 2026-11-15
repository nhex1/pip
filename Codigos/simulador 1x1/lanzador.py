import tkinter as tk
from tkinter import ttk, messagebox

from configuracion import (CUADROS_POR_SEGUNDO, FLUJO_SATURACION_POR_HORA, tasa_por_cuadro,
                           VEHICULOS_EN_EL_ACCESO, VEHICULOS_EN_LA_INTERSECCION,
                           UMBRAL_X_MPC2, UMBRAL_Y_MPC2, DESACELERACION_MS2)
from controlador_webster import calcular_plan

# =====================================================================
# MENÚ TKINTER DE CONFIGURACIÓN
# =====================================================================
# Primero se elige qué controlador se quiere usar y después se piden
# solamente los parámetros que le corresponden; los campos que no
# aplican quedan deshabilitados. La gestión de prioridad por ambulancia
# se activa o se desactiva con una casilla, de modo que la misma
# simulación sirve para medir con y sin interrupciones.

CONTROLADORES = ["Timers Fijos", "Webster", "Heuristico", "Heuristico sin justicia",
                 "MPC", "MPC2"]


def abrir_menu_configuracion():
    root = tk.Tk()
    root.title("Lanzador - Simulador 1x1")
    root.geometry("520x760")
    root.eval('tk::PlaceWindow . center')

    config = {}

    # -----------------------------------------------------------------
    # Marco con barra de desplazamiento: el formulario es largo y así
    # entra en pantallas de cualquier altura.
    # -----------------------------------------------------------------
    contenedor = tk.Frame(root)
    contenedor.pack(fill=tk.BOTH, expand=True)

    lienzo = tk.Canvas(contenedor, borderwidth=0, highlightthickness=0)
    barra = ttk.Scrollbar(contenedor, orient="vertical", command=lienzo.yview)
    marco = tk.Frame(lienzo)

    marco.bind("<Configure>", lambda e: lienzo.configure(scrollregion=lienzo.bbox("all")))
    lienzo.create_window((0, 0), window=marco, anchor="nw")
    lienzo.configure(yscrollcommand=barra.set)
    lienzo.pack(side="left", fill="both", expand=True, padx=10, pady=10)
    barra.pack(side="right", fill="y")

    def rueda(evento):
        lienzo.yview_scroll(int(-1 * (evento.delta / 120)), "units")
    lienzo.bind_all("<MouseWheel>", rueda)

    fila = 0

    def separador(titulo):
        nonlocal fila
        ttk.Separator(marco, orient='horizontal').grid(row=fila, column=0, columnspan=4, sticky='ew', pady=8)
        fila = fila + 1
        tk.Label(marco, text=titulo, font=("Arial", 10, "bold")).grid(row=fila, column=0, columnspan=4)
        fila = fila + 1

    # -----------------------------------------------------------------
    # Controlador, semilla y amarillo
    # -----------------------------------------------------------------
    tk.Label(marco, text="Controlador:").grid(row=fila, column=0, sticky='e', pady=4)
    var_controlador = tk.StringVar(value="Timers Fijos")
    combo_controlador = ttk.Combobox(marco, textvariable=var_controlador,
                                     values=CONTROLADORES, state="readonly", width=18)
    combo_controlador.grid(row=fila, column=1, columnspan=3, sticky='w', pady=4)
    fila = fila + 1

    tk.Label(marco, text="Semilla (Seed):").grid(row=fila, column=0, sticky='e', pady=4)
    var_seed = tk.IntVar(value=42)
    tk.Entry(marco, textvariable=var_seed, width=10).grid(row=fila, column=1, sticky='w', pady=4)

    tk.Label(marco, text="Amarillo Global (s):").grid(row=fila, column=2, sticky='e', pady=4)
    var_amarillo = tk.IntVar(value=2)
    tk.Entry(marco, textvariable=var_amarillo, width=10).grid(row=fila, column=3, sticky='w', pady=4)
    fila = fila + 1

    # -----------------------------------------------------------------
    # Timers fijos
    # -----------------------------------------------------------------
    separador("Timers Fijos")

    tk.Label(marco, text="Verde Norte (s):").grid(row=fila, column=0, sticky='e', pady=2)
    var_verde_n = tk.IntVar(value=4)
    ent_verde_n = tk.Entry(marco, textvariable=var_verde_n, width=10)
    ent_verde_n.grid(row=fila, column=1, sticky='w', pady=2)

    tk.Label(marco, text="Verde Oeste (s):").grid(row=fila, column=2, sticky='e', pady=2)
    var_verde_o = tk.IntVar(value=4)
    ent_verde_o = tk.Entry(marco, textvariable=var_verde_o, width=10)
    ent_verde_o.grid(row=fila, column=3, sticky='w', pady=2)
    fila = fila + 1

    # -----------------------------------------------------------------
    # Webster
    # -----------------------------------------------------------------
    separador("Webster (plan calculado desde los lambdas)")

    tk.Label(marco, text="No tiene parámetros propios: el ciclo y el reparto salen de las\n"
                         "tasas de llegada declaradas más abajo y del amarillo.",
             font=("Arial", 8, "italic"), justify="center").grid(row=fila, column=0, columnspan=4)
    fila = fila + 1

    var_plan_webster = tk.StringVar(value="")
    tk.Label(marco, textvariable=var_plan_webster, font=("Consolas", 9),
             fg="#1f5fa8", justify="center").grid(row=fila, column=0, columnspan=4, pady=2)
    fila = fila + 1

    # -----------------------------------------------------------------
    # MPC: horizonte común a las dos variantes
    # -----------------------------------------------------------------
    separador("MPC (común a las dos variantes)")

    tk.Label(marco, text="Horizonte (Np):").grid(row=fila, column=0, sticky='e', pady=2)
    var_horizonte = tk.IntVar(value=6)
    ent_horizonte = tk.Spinbox(marco, from_=1, to=10, textvariable=var_horizonte, width=8)
    ent_horizonte.grid(row=fila, column=1, sticky='w', pady=2)
    fila = fila + 1

    # -----------------------------------------------------------------
    # MPC de pesos fijos
    # -----------------------------------------------------------------
    separador("MPC (pesos fijos)")

    tk.Label(marco, text="Q_N:").grid(row=fila, column=0, sticky='e')
    var_qn = tk.DoubleVar(value=1.0)
    ent_qn = tk.Entry(marco, textvariable=var_qn, width=8)
    ent_qn.grid(row=fila, column=1)

    tk.Label(marco, text="Q_O:").grid(row=fila, column=2, sticky='e')
    var_qo = tk.DoubleVar(value=1.0)
    ent_qo = tk.Entry(marco, textvariable=var_qo, width=8)
    ent_qo.grid(row=fila, column=3)
    fila = fila + 1

    tk.Label(marco, text="R (cambio):").grid(row=fila, column=0, sticky='e')
    var_r = tk.DoubleVar(value=0.1)
    ent_r = tk.Entry(marco, textvariable=var_r, width=8)
    ent_r.grid(row=fila, column=1)
    fila = fila + 1

    # -----------------------------------------------------------------
    # MPC2 con ponderación adaptativa
    # -----------------------------------------------------------------
    separador("MPC2 (ponderación adaptativa)")

    tk.Label(marco, text="En la decisión actúa solo el cociente R / Q, así que Q queda en 1 en los\n"
                         "tres intervalos y el ajuste lo lleva R. Los valores por defecto salen de\n"
                         "un barrido sobre el simulador: el R óptimo crece con la demanda.",
             font=("Arial", 8, "italic"), justify="center").grid(row=fila, column=0, columnspan=4)
    fila = fila + 1

    tk.Label(marco, text=f"Los umbrales salen de la capacidad del acceso: entran "
                         f"{VEHICULOS_EN_EL_ACCESO} vehículos\ndetenidos en cada uno, "
                         f"{VEHICULOS_EN_LA_INTERSECCION} entre los dos, y el rango se "
                         f"parte en tres.",
             font=("Arial", 8, "italic"), justify="center").grid(row=fila, column=0, columnspan=4)
    fila = fila + 1

    tk.Label(marco, text="Umbral X:").grid(row=fila, column=0, sticky='e', pady=2)
    var_ux = tk.IntVar(value=UMBRAL_X_MPC2)
    ent_ux = tk.Entry(marco, textvariable=var_ux, width=8)
    ent_ux.grid(row=fila, column=1, sticky='w', pady=2)

    tk.Label(marco, text="Umbral Y:").grid(row=fila, column=2, sticky='e', pady=2)
    var_uy = tk.IntVar(value=UMBRAL_Y_MPC2)
    ent_uy = tk.Entry(marco, textvariable=var_uy, width=8)
    ent_uy.grid(row=fila, column=3, sticky='w', pady=2)
    fila = fila + 1

    campos_mpc2 = [ent_ux, ent_uy]
    variables_mpc2 = {}

    for numero, (etiqueta, qn_def, qo_def, r_def) in enumerate(
            [(f"Intervalo 1 (0 a {UMBRAL_X_MPC2 - 1} vehículos)", 1.0, 1.0, 3.0),
             (f"Intervalo 2 ({UMBRAL_X_MPC2} a {UMBRAL_Y_MPC2 - 1} vehículos)", 1.0, 1.0, 50.0),
             (f"Intervalo 3 ({UMBRAL_Y_MPC2} vehículos o más)", 1.0, 1.0, 100.0)], start=1):

        tk.Label(marco, text=etiqueta, font=("Arial", 9, "italic")).grid(row=fila, column=0, columnspan=4)
        fila = fila + 1

        tk.Label(marco, text=f"Q_N {numero}:").grid(row=fila, column=0, sticky='e')
        v_qn = tk.DoubleVar(value=qn_def)
        e_qn = tk.Entry(marco, textvariable=v_qn, width=8)
        e_qn.grid(row=fila, column=1)

        tk.Label(marco, text=f"Q_O {numero}:").grid(row=fila, column=2, sticky='e')
        v_qo = tk.DoubleVar(value=qo_def)
        e_qo = tk.Entry(marco, textvariable=v_qo, width=8)
        e_qo.grid(row=fila, column=3)
        fila = fila + 1

        tk.Label(marco, text=f"R {numero}:").grid(row=fila, column=0, sticky='e')
        v_r = tk.DoubleVar(value=r_def)
        e_r = tk.Entry(marco, textvariable=v_r, width=8)
        e_r.grid(row=fila, column=1)
        fila = fila + 1

        variables_mpc2[f"Q_N_{numero}"] = v_qn
        variables_mpc2[f"Q_O_{numero}"] = v_qo
        variables_mpc2[f"R_{numero}"] = v_r
        campos_mpc2 = campos_mpc2 + [e_qn, e_qo, e_r]

    # -----------------------------------------------------------------
    # Tráfico
    # -----------------------------------------------------------------
    separador("Demanda (arribos de Poisson)")

    tk.Label(marco, text=f"Flujo de saturación del acceso: {FLUJO_SATURACION_POR_HORA:.0f} veh/h",
             font=("Arial", 8, "italic")).grid(row=fila, column=0, columnspan=4)
    fila = fila + 1

    tk.Label(marco, text="Demanda Norte (veh/h):").grid(row=fila, column=0, sticky='e', pady=2)
    var_lambda_n = tk.DoubleVar(value=500)
    tk.Entry(marco, textvariable=var_lambda_n, width=10).grid(row=fila, column=1, sticky='w', pady=2)

    tk.Label(marco, text="Demanda Oeste (veh/h):").grid(row=fila, column=2, sticky='e', pady=2)
    var_lambda_o = tk.DoubleVar(value=350)
    tk.Entry(marco, textvariable=var_lambda_o, width=10).grid(row=fila, column=3, sticky='w', pady=2)
    fila = fila + 1

    # -----------------------------------------------------------------
    # Prioridad por ambulancia
    # -----------------------------------------------------------------
    separador("Prioridad por ambulancia")

    var_con_ambulancias = tk.BooleanVar(value=True)
    tk.Checkbutton(marco, text="Activar la interrupción por ambulancia",
                   variable=var_con_ambulancias).grid(row=fila, column=0, columnspan=4)
    fila = fila + 1

    tk.Label(marco, text="Ambulancias Norte (veh/h):").grid(row=fila, column=0, sticky='e', pady=2)
    var_lambda_amb_n = tk.DoubleVar(value=6)
    ent_amb_n = tk.Entry(marco, textvariable=var_lambda_amb_n, width=10)
    ent_amb_n.grid(row=fila, column=1, sticky='w', pady=2)

    tk.Label(marco, text="Ambulancias Oeste (veh/h):").grid(row=fila, column=2, sticky='e', pady=2)
    var_lambda_amb_o = tk.DoubleVar(value=6)
    ent_amb_o = tk.Entry(marco, textvariable=var_lambda_amb_o, width=10)
    ent_amb_o.grid(row=fila, column=3, sticky='w', pady=2)
    fila = fila + 1

    # -----------------------------------------------------------------
    # Frenado de los vehículos
    # -----------------------------------------------------------------
    # Sin marcar, el frenado es instantáneo, que es el modelo con el que
    # se hizo el ensayo de los controladores. Marcado, los vehículos
    # frenan de a poco con la desaceleración que indica la barra.
    separador("Frenado de los vehículos")

    var_frenado_limitado = tk.BooleanVar(value=False)

    def actualizar_barra_de_frenado():
        if var_frenado_limitado.get() == True:
            barra_desaceleracion.config(state='normal')
        else:
            barra_desaceleracion.config(state='disabled')

    tk.Checkbutton(marco, text="Frenar con desaceleración limitada (sin marcar: frenado instantáneo)",
                   variable=var_frenado_limitado,
                   command=actualizar_barra_de_frenado).grid(row=fila, column=0, columnspan=4)
    fila = fila + 1

    tk.Label(marco, text="Desaceleración (m/s²):").grid(row=fila, column=0, sticky='e', pady=2)
    var_desaceleracion = tk.DoubleVar(value=DESACELERACION_MS2)
    barra_desaceleracion = tk.Scale(marco, variable=var_desaceleracion, from_=2.0, to=8.0,
                                    resolution=0.5, orient='horizontal', length=260)
    barra_desaceleracion.grid(row=fila, column=1, columnspan=3, sticky='w', pady=2)
    actualizar_barra_de_frenado()
    fila = fila + 1

    # -----------------------------------------------------------------
    # Corrida headless
    # -----------------------------------------------------------------
    separador("Corrida Headless")

    var_headless = tk.BooleanVar(value=False)
    tk.Checkbutton(marco, text="Correr primero en modo Headless (sin gráficos)",
                   variable=var_headless).grid(row=fila, column=0, columnspan=4)
    fila = fila + 1

    tk.Label(marco, text="Duración Headless (min):").grid(row=fila, column=0, sticky='e', pady=2)
    var_minutos_headless = tk.IntVar(value=1)
    tk.Spinbox(marco, from_=1, to=180, textvariable=var_minutos_headless,
               width=8).grid(row=fila, column=1, sticky='w', pady=2)
    fila = fila + 1

    # -----------------------------------------------------------------
    # Habilitación de campos según el controlador elegido
    # -----------------------------------------------------------------
    campos_timers = [ent_verde_n, ent_verde_o]
    campos_mpc_comun = [ent_horizonte]
    campos_mpc_fijo = [ent_qn, ent_qo, ent_r]
    campos_ambulancia = [ent_amb_n, ent_amb_o]

    def habilitar(campos, encendido):
        for campo in campos:
            if encendido == True:
                campo.config(state="normal")
            else:
                campo.config(state="disabled")

    def refrescar_plan_webster(*args):
        try:
            plan = calcular_plan(tasa_por_cuadro(var_lambda_n.get()),
                                 tasa_por_cuadro(var_lambda_o.get()),
                                 var_amarillo.get() * CUADROS_POR_SEGUNDO)
        except Exception:
            var_plan_webster.set("")
            return
        if plan['saturado'] == True:
            aviso = "  (saturado: Y >= 0,90)"
        else:
            aviso = ""
        var_plan_webster.set(
            f"Y = {plan['y_total']:.2f}{aviso}\n"
            f"ciclo = {plan['ciclo_segundos']:.1f} s   "
            f"verde N = {plan['verde_n_segundos']:.1f} s   "
            f"verde O = {plan['verde_o_segundos']:.1f} s")

    def actualizar_campos(*args):
        elegido = var_controlador.get()
        habilitar(campos_timers, elegido == "Timers Fijos")
        habilitar(campos_mpc_comun, elegido in ("MPC", "MPC2"))
        habilitar(campos_mpc_fijo, elegido == "MPC")
        habilitar(campos_mpc2, elegido == "MPC2")
        refrescar_plan_webster()

    def actualizar_ambulancias(*args):
        habilitar(campos_ambulancia, var_con_ambulancias.get())

    combo_controlador.bind("<<ComboboxSelected>>", actualizar_campos)
    var_con_ambulancias.trace_add("write", actualizar_ambulancias)
    for variable in (var_lambda_n, var_lambda_o, var_amarillo):
        variable.trace_add("write", refrescar_plan_webster)

    actualizar_campos()
    actualizar_ambulancias()

    # -----------------------------------------------------------------
    # Botón de inicio
    # -----------------------------------------------------------------
    def iniciar():
        try:
            config['Controlador'] = var_controlador.get()
            config['Seed'] = var_seed.get()
            config['Amarillo'] = var_amarillo.get()

            config['Verde_N'] = var_verde_n.get()
            config['Verde_O'] = var_verde_o.get()

            config['Horizonte'] = var_horizonte.get()

            config['mpc_pesos'] = {
                'Q_N': var_qn.get(),
                'Q_O': var_qo.get(),
                'R': var_r.get(),
            }

            parametros_mpc2 = {'umbral_x': var_ux.get(), 'umbral_y': var_uy.get()}
            for clave in variables_mpc2:
                parametros_mpc2[clave] = variables_mpc2[clave].get()
            config['mpc_params'] = parametros_mpc2

            config['Demanda_N'] = var_lambda_n.get()
            config['Demanda_O'] = var_lambda_o.get()

            config['Con_Ambulancias'] = var_con_ambulancias.get()
            if config['Con_Ambulancias'] == True:
                config['Demanda_Ambulancia_N'] = var_lambda_amb_n.get()
                config['Demanda_Ambulancia_O'] = var_lambda_amb_o.get()
            else:
                # Sin prioridad activada tampoco se generan ambulancias,
                # para que la corrida sea comparable con las demás.
                config['Demanda_Ambulancia_N'] = 0.0
                config['Demanda_Ambulancia_O'] = 0.0

            config['Frenado_Limitado'] = var_frenado_limitado.get()
            config['Desaceleracion'] = var_desaceleracion.get()

            config['Modo_Headless'] = var_headless.get()
            config['Minutos_Headless'] = var_minutos_headless.get()

            if config['Amarillo'] <= 0:
                messagebox.showerror("Error", "El amarillo debe ser mayor a 0")
                return

            if config['Controlador'] == "Timers Fijos":
                if config['Verde_N'] <= 0 or config['Verde_O'] <= 0:
                    messagebox.showerror("Error", "Los tiempos de verde deben ser mayores a 0")
                    return

            if config['Controlador'] == "MPC2":
                if config['mpc_params']['umbral_x'] >= config['mpc_params']['umbral_y']:
                    messagebox.showerror("Error", "El Umbral X debe ser menor al Umbral Y")
                    return

            root.destroy()
        except (ValueError, tk.TclError):
            messagebox.showerror("Error", "Valores inválidos")

    tk.Button(root, text="INICIAR SIMULACIÓN", bg="lightgreen",
              font=("Arial", 12, "bold"), command=iniciar).pack(pady=10)

    root.protocol("WM_DELETE_WINDOW", root.destroy)
    root.mainloop()

    if not config:
        exit(0)  # El usuario cerró la ventana sin iniciar

    return config
