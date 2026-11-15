import cv2
import os

# =====================================================================
# EXTRACCION DE CUADROS DE UNA TOMA
# =====================================================================
# Cada visita a Ferrogas es una toma distinta y cada una va a su propia
# carpeta. Lo unico que hay que cambiar para procesar otra es TOMA.
#
# La toma de las 14:33 se extrajo con un cuadro cada 5 segundos y dio
# 297 imagenes: es la que se usa para entrenar. Las otras dos se
# extraen cada 20 segundos, porque son conjuntos de prueba y no
# necesitan tantos cuadros. Con 20 segundos quedan unas 75 imagenes por
# toma y alrededor de 280 vehiculos distintos en cada una, que alcanza
# para informar una metrica y es la cuarta parte del trabajo de
# anotacion de la primera.

TOMAS = {
    "1433": {"video": "WIN_20260810_14_33_26_Pro.mp4",
             "carpeta": "capturas ferrogas",
             "intervalo": 5},

    "09":   {"video": "",                      # completar con el nombre del archivo
             "carpeta": "capturas ferrogas 09",
             "intervalo": 20},

    "18":   {"video": "",                      # completar con el nombre del archivo
             "carpeta": "capturas ferrogas 18",
             "intervalo": 20},
}

TOMA = "09"

# ---------------------------------------------------------------------

datos = TOMAS[TOMA]
if datos["video"] == "":
    print(f"Falta el nombre del archivo de video de la toma '{TOMA}'.")
    print("Copialo a dataset/raw/ y escribi su nombre en TOMAS.")
    exit()

BASE = os.path.dirname(os.path.abspath(__file__))
video_path = os.path.join(BASE, "..", "dataset", "raw", datos["video"])
output_dir = os.path.join(BASE, "..", "dataset", "raw", datos["carpeta"])
interval_seconds = datos["intervalo"]

os.makedirs(output_dir, exist_ok=True)

cap = cv2.VideoCapture(video_path)

if not cap.isOpened():
    print(f"Error al abrir el video: {video_path}")
    exit()

fps = cap.get(cv2.CAP_PROP_FPS)
total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
duration = total_frames / fps

print(f"Toma '{TOMA}': {datos['video']}")
print(f"FPS: {fps:.2f}, Duracion: {duration:.2f} s ({duration/60:.1f} min), Cuadros: {total_frames}")
print(f"Un cuadro cada {interval_seconds} s -> unas {int(duration/interval_seconds)} imagenes")
print(f"Salida: {datos['carpeta']}")
print()

saved_count = 0
current_time = 0.0

while current_time < duration:
    cap.set(cv2.CAP_PROP_POS_MSEC, current_time * 1000)
    ret, frame = cap.read()

    if not ret:
        break

    output_path = os.path.join(output_dir, f"frame_{saved_count:04d}.jpg")
    cv2.imwrite(output_path, frame)
    saved_count += 1

    current_time += interval_seconds

cap.release()
print(f"Proceso finalizado. Se guardaron {saved_count} imagenes en '{output_dir}'.")
