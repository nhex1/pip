# Control adaptativo de paso vehicular mediante visión artificial

Proyecto Integrador Profesional — Ingeniería Electrónica
Facultad de Ingeniería, Universidad Nacional del Comahue

**Autor:** Andrés Leonel Goinhex
**Director:** Dario Mendieta

---

## Descripción

Propuesta de control adaptativo de semáforos para una intersección urbana, basada
en la estimación de ocupación espacial mediante detección de vehículos por visión
artificial, con gestión de prioridad para vehículos de emergencia.

El trabajo tiene dos componentes que se validan por separado y luego se integran:

1. **Detección y clasificación de vehículos** con redes convolucionales, entrenadas
   por transferencia sobre secuencias de video capturadas en una intersección real
   y sobre un banco de pruebas a escala.
2. **Lógica de control adaptativo**, implementada en un simulador microscópico de
   tránsito propio, que compara distintas estrategias de asignación de fases contra
   una línea de base de temporización fija.

---

## Estructura del repositorio

```
Codigos/                    Simuladores de tránsito (Python + Pygame)
  Codigos 1X1/                una intersección
    timers fijos 1x1/           temporización fija (línea de base)
    control heuristico 1/       vaciado de lotes
    Mpc 1/                      control predictivo
    Mpc 2/                      control predictivo con pesos por umbrales
  Codigos 3x2/                red de 6 intersecciones
    timers fijos 3x2/
    3x2 por presiones/          control por presión de colas
  MxN/                        red de M×N intersecciones (versión general)

Entrenamiento YOLO/         Detección de vehículos
  extraer_frames_ferrogas.py    muestreo de frames del video de campo
  anotador_yolo.py              herramienta de etiquetado propia
  preparar_dataset_ferrogas.py  partición train/val
  entrenar_ferrogas.py          entrenamiento por transferencia
  comparar_modelos.py           comparación cualitativa base vs reentrenado
  auditar_dataset.py            estadísticas de clases y tamaños
  runs/                         métricas y curvas de cada corrida

Resultados/                 Figuras y evidencias
Informes/                   Plan de trabajo y documentación
Bibliografia/               Notebooks de material procesado
```

---

## Estructura de cada simulador

Todos los simuladores comparten la misma organización, lo que permite comparar
estrategias de control cambiando un solo módulo:

| Módulo | Responsabilidad |
|---|---|
| `main.py` | Bucle de simulación, generación de arribos, recolección de métricas |
| `configuracion.py` | Geometría de la red y parámetros del modelo |
| `vehiculo.py` | Modelo microscópico de seguimiento vehicular |
| `interfaz.py` | Menú de configuración y visualización |
| `controlador*.py` | **La estrategia de control** — es lo que cambia entre variantes |

---

## Estrategias de control implementadas

| Estrategia | Descripción |
|---|---|
| Temporización fija | Ciclos preprogramados de lazo abierto. Línea de base |
| Vaciado de lotes | Heurística: se despacha el lote detectado hasta agotarlo |
| Control predictivo (MPC) | Minimiza un costo cuadrático sobre las colas en un horizonte finito |
| MPC con umbrales | Idem, con pesos conmutados según el nivel de demanda |
| Presión de colas | Control distribuido con prevención de bloqueo por sobresaturación |

---

## Datos no incluidos

Por tamaño y por derechos de autor, el repositorio **no incluye**:

- El video de campo (3,2 GB)
- Las imágenes y etiquetas de los datasets
- Los pesos entrenados (`.pt`)
- Los PDFs de bibliografía

Las métricas de cada entrenamiento (`results.csv`, `args.yaml`) y las curvas de
evaluación sí están versionadas, de modo que los resultados son verificables sin
necesidad de los datos originales.

---

## Requisitos

```
ultralytics >= 8.0.0
opencv-python >= 4.8.0
numpy
pygame
scipy
matplotlib
```

Instalación:

```bash
pip install -r "Entrenamiento YOLO/requirements.txt"
```

---

## Uso

Ejecutar un simulador:

```bash
cd "Codigos/MxN"
python main.py
```

Auditar los datasets:

```bash
cd "Entrenamiento YOLO"
python auditar_dataset.py
```

---

## Estado

Trabajo en curso. Ver `Informes/` para el plan de trabajo y el cronograma.
