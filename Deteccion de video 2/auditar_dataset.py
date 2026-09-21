# -*- coding: utf-8 -*-
"""
auditar_dataset.py
------------------
Audita los datasets YOLO del proyecto y produce los numeros que se citan
en la justificacion metodologica del informe:

  - Cantidad de instancias por clase (train / val / total)
  - Porcentaje de participacion de cada clase
  - Tamanio medio de los objetos en pixeles equivalentes
  - Estimacion de horas de filmacion necesarias para alcanzar una
    cantidad objetivo de eventos de una clase de baja frecuencia
  - Deteccion de particiones invalidas (val apuntando a train)

Uso:
    python auditar_dataset.py

Ubicar en:  .../pip/Deteccion de video 2/auditar_dataset.py
"""

import os
import glob
import sys

# ---------------------------------------------------------------------
# CONFIGURACION
# ---------------------------------------------------------------------

BASE = os.path.dirname(os.path.abspath(__file__))

DATASETS = [
    {
        "nombre": "Ferrogas (campo real)",
        "raiz": os.path.join(BASE, "Validacion real 2.2", "dataset", "yolo"),
        "clases": {0: "Auto", 1: "Colectivo", 2: "Moto", 3: "Ambulancia"},
        "yaml": os.path.join(BASE, "Validacion real 2.2", "dataset", "yolo", "dataset_ferrogas.yaml"),
        "particion_train": "train",
        "particion_val": "val",
        # Parametros de la filmacion de campo, para la estimacion de horas
        "duracion_video_s": 2970.0,   # 594 frames extraidos cada 5 s
        "intervalo_frames_s": 5.0,
    },
    {
        "nombre": "Maqueta (banco de pruebas)",
        "raiz": os.path.join(BASE, "Validacion multiclase 2.1", "dataset", "maqueta_manual"),
        "clases": {0: "ambulancia", 1: "auto", 2: "camion"},
        "yaml": os.path.join(BASE, "Validacion multiclase 2.1", "dataset", "maqueta_manual", "data.yaml"),
        "particion_train": "80% entrenamiento",
        "particion_val": "20% validacion",
        "duracion_video_s": None,
        "intervalo_frames_s": None,
    },
]

IMGSZ = 640            # resolucion de entrenamiento, para expresar areas en px
EVENTOS_OBJETIVO = 200  # instancias independientes deseadas de la clase rara


# ---------------------------------------------------------------------
# LECTURA DE ETIQUETAS
# ---------------------------------------------------------------------

def leer_particion(raiz, subset):
    """Devuelve (n_archivos, lista de (clase, area_normalizada))."""
    carpeta = os.path.join(raiz, "labels", subset)
    if not os.path.isdir(carpeta):
        # Algunos datasets guardan las etiquetas sin subcarpeta de particion
        carpeta = os.path.join(raiz, "labels")
        if not os.path.isdir(carpeta):
            return 0, []

    cajas = []
    archivos = sorted(glob.glob(os.path.join(carpeta, "*.txt")))
    for ruta in archivos:
        try:
            with open(ruta, "r", encoding="utf-8", errors="ignore") as f:
                for linea in f:
                    partes = linea.split()
                    if len(partes) < 5:
                        continue
                    try:
                        clase = int(float(partes[0]))
                        w = float(partes[3])
                        h = float(partes[4])
                    except ValueError:
                        continue
                    cajas.append((clase, w * h))
        except OSError:
            continue
    return len(archivos), cajas


def resumir(cajas, clases):
    """Agrupa las cajas por clase y calcula conteo y area media."""
    conteo = {}
    areas = {}
    for clase, area in cajas:
        conteo[clase] = conteo.get(clase, 0) + 1
        areas.setdefault(clase, []).append(area)

    filas = []
    total = sum(conteo.values())
    for clase in sorted(set(list(conteo.keys()) + list(clases.keys()))):
        n = conteo.get(clase, 0)
        lista = areas.get(clase, [])
        area_media = (sum(lista) / len(lista)) if lista else 0.0
        lado_px = (area_media ** 0.5) * IMGSZ if area_media > 0 else 0.0
        pct = (100.0 * n / total) if total else 0.0
        filas.append({
            "clase": clase,
            "nombre": clases.get(clase, "clase_%d" % clase),
            "n": n,
            "pct": pct,
            "lado_px": lado_px,
        })
    return filas, total


# ---------------------------------------------------------------------
# VERIFICACION DE LA PARTICION
# ---------------------------------------------------------------------

def verificar_yaml(ruta_yaml):
    """Detecta el caso val == train, que invalida toda metrica de validacion."""
    if not os.path.isfile(ruta_yaml):
        return "  [!] No se encontro el archivo .yaml: %s" % ruta_yaml

    train = val = path = None
    with open(ruta_yaml, "r", encoding="utf-8", errors="ignore") as f:
        for linea in f:
            limpia = linea.strip()
            if limpia.startswith("train:"):
                train = limpia.split(":", 1)[1].strip()
            elif limpia.startswith("val:"):
                val = limpia.split(":", 1)[1].strip()
            elif limpia.startswith("path:"):
                path = limpia.split(":", 1)[1].strip()

    mensajes = []
    if train and val and train == val:
        mensajes.append(
            "  [!] PARTICION INVALIDA: 'val' apunta al mismo directorio que 'train' (%s).\n"
            "      Toda metrica de validacion de este dataset esta medida sobre\n"
            "      imagenes vistas durante el entrenamiento y NO es reportable." % val
        )
    if path and not os.path.isdir(path):
        mensajes.append(
            "  [!] La ruta 'path' del yaml no existe en esta maquina:\n      %s" % path
        )
    if not mensajes:
        mensajes.append("  [ok] Particion train/val declarada correctamente.")
    return "\n".join(mensajes)


# ---------------------------------------------------------------------
# ESTIMACION DE ESFUERZO DE CAPTURA
# ---------------------------------------------------------------------

def estimar_filmacion(n_clase, total_cajas, duracion_s, intervalo_s, objetivo):
    """
    Estima cuantas horas de filmacion continua harian falta para reunir
    'objetivo' eventos independientes de una clase rara, extrapolando la
    tasa observada en el material ya capturado.
    """
    if not duracion_s or not intervalo_s or n_clase <= 0:
        return None

    # Un vehiculo tarda unos segundos en cruzar el encuadre: a un muestreo
    # de 'intervalo_s' aparece en aproximadamente 1 frame por evento.
    frames_por_evento = 1.0
    eventos_observados = n_clase / frames_por_evento

    horas_capturadas = duracion_s / 3600.0
    tasa_por_hora = eventos_observados / horas_capturadas if horas_capturadas else 0.0
    if tasa_por_hora <= 0:
        return None

    horas_necesarias = objetivo / tasa_por_hora
    return {
        "eventos_observados": eventos_observados,
        "horas_capturadas": horas_capturadas,
        "tasa_por_hora": tasa_por_hora,
        "horas_necesarias": horas_necesarias,
    }


# ---------------------------------------------------------------------
# PRINCIPAL
# ---------------------------------------------------------------------

def main():
    print()
    print("=" * 74)
    print(" AUDITORIA DE DATASETS - PIP Goinhex".center(74))
    print("=" * 74)

    for ds in DATASETS:
        print()
        print("-" * 74)
        print(" %s" % ds["nombre"])
        print(" %s" % ds["raiz"])
        print("-" * 74)

        if not os.path.isdir(ds["raiz"]):
            print("  [!] No se encontro el directorio. Se omite.")
            continue

        n_train, cajas_train = leer_particion(ds["raiz"], ds["particion_train"])
        n_val, cajas_val = leer_particion(ds["raiz"], ds["particion_val"])

        print("  Imagenes etiquetadas:  train = %d   val = %d" % (n_train, n_val))
        print()
        print(verificar_yaml(ds["yaml"]))
        print()

        todas = cajas_train + cajas_val
        filas, total = resumir(todas, ds["clases"])

        if total == 0:
            print("  [!] No se encontraron cajas etiquetadas.")
            continue

        print("  %-14s %8s %9s %14s" % ("CLASE", "N", "%", "LADO MEDIO"))
        print("  " + "-" * 50)
        for fila in filas:
            print("  %-14s %8d %8.2f%% %11.0f px" % (
                fila["nombre"], fila["n"], fila["pct"], fila["lado_px"]))
        print("  " + "-" * 50)
        print("  %-14s %8d %8.2f%%" % ("TOTAL", total, 100.0))

        # Clase minoritaria con al menos una instancia
        presentes = [f for f in filas if f["n"] > 0]
        if not presentes:
            continue
        rara = min(presentes, key=lambda f: f["n"])

        est = estimar_filmacion(
            rara["n"], total,
            ds["duracion_video_s"], ds["intervalo_frames_s"],
            EVENTOS_OBJETIVO,
        )

        if est:
            print()
            print("  ESTIMACION DE ESFUERZO DE CAPTURA - clase '%s'" % rara["nombre"])
            print("    Material capturado ............ %.2f h" % est["horas_capturadas"])
            print("    Eventos observados ............ %.0f" % est["eventos_observados"])
            print("    Tasa de ocurrencia ............ %.2f eventos/hora" % est["tasa_por_hora"])
            print("    Para reunir %d eventos ....... %.0f h de filmacion continua"
                  % (EVENTOS_OBJETIVO, est["horas_necesarias"]))
            print("    (equivalente a %.1f jornadas de 8 h en la misma interseccion)"
                  % (est["horas_necesarias"] / 8.0))

        # Clases con soporte insuficiente
        debiles = [f for f in presentes if f["n"] < 50]
        if debiles:
            print()
            print("  Clases con soporte insuficiente (< 50 instancias):")
            for f in debiles:
                print("    - %-12s %4d instancias (%.2f%%)" % (f["nombre"], f["n"], f["pct"]))

    print()
    print("=" * 74)
    print(" Fin de la auditoria.")
    print("=" * 74)
    print()


if __name__ == "__main__":
    sys.exit(main())
