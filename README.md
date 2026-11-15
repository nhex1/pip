# Control adaptativo de paso vehicular mediante visión artificial

Proyecto Integrador Profesional — Ingeniería Electrónica
Facultad de Ingeniería, Universidad Nacional del Comahue

**Autor:** Andrés Leonel Goinhex
**Director:** Dario Mendieta

---

## Descripción

Propuesta de control adaptativo de semáforos para una intersección de dos
accesos, con prioridad para vehículos de emergencia. El trabajo tiene dos
partes:

1. **Medición del estado por visión artificial.** Comparación de arquitecturas
   de detección de una y de dos etapas, entrenadas por transferencia sobre un
   conjunto de datos propio.
2. **Ley de decisión.** Seis controladores (tres familias con dos variantes
   cada una) comparados sobre un simulador microscópico de tránsito propio.

Este repositorio contiene solamente los scripts.

---

## Estructura

```
Codigos/
  simulador 1x1/              Simulador de la intersección y controladores
    main.py                     lanzador y simulación con ventana
    lanzador.py                 menú de configuración
    configuracion.py            escala, geometría y parámetros físicos
    vehiculo.py                 modelo microscópico del vehículo
    paso_control.py             máquina de estados del semáforo
    controlador_*.py            una estrategia por archivo
    simulacion_headless.py      corrida sin gráficos
    comparar_controladores.py   ensayo de los seis controladores
    calibrar_saturacion.py      medición del flujo de saturación
  MxN/                        Versión preliminar para una red de varias
                              intersecciones (fuera del alcance del informe)

Deteccion de video 2/
  Validacion real 2.2/scripts/        Conjunto de campo: extracción de cuadros,
                                      anotador, partición y entrenamiento
  Validacion multiclase 2.1/scripts/  Arquitecturas, entrenamiento, métricas
                                      y medición de cuadros por segundo
```

---

## Controladores

| Familia | Variantes |
|---|---|
| Tiempo fijo | Plan cargado a mano · plan calculado por el método de Webster |
| Heurístico por vaciado de lotes | Con condición de justicia · sin condición de justicia |
| Predictivo basado en modelo | Ponderación fija · ponderación adaptativa a la demanda |

---

## Uso

Abrir el simulador:

```bash
cd "Codigos/simulador 1x1"
python main.py
```

Repetir el ensayo de los controladores (seis controladores, cuatro niveles de
demanda, diez semillas, corridas de veinte minutos simulados):

```bash
python comparar_controladores.py
```

Medir el flujo de saturación del acceso:

```bash
python calibrar_saturacion.py
```

En el lanzador el frenado de los vehículos es instantáneo por defecto, que es
el modelo con el que se hizo el ensayo. La casilla "Frenar con desaceleración
limitada" activa un frenado gradual con el valor que indica la barra.

---

## Requisitos

Python 3 con `pygame` y `numpy` para el simulador. Para la detección:

```bash
pip install -r "Deteccion de video 2/requirements.txt"
```

---

## Datos no incluidos

Por tamaño y por derechos de autor, el repositorio no incluye el video de
campo, las imágenes y etiquetas de los conjuntos de datos, los pesos
entrenados ni la bibliografía.
