import cv2
import os

BASE = os.path.dirname(os.path.abspath(__file__))
video_path = os.path.join(BASE, "..", "dataset", "raw", "WIN_20260810_14_33_26_Pro.mp4")
output_dir = os.path.join(BASE, "..", "dataset", "raw", "capturas ferrogas")

# Crear la carpeta de salida si no existe
os.makedirs(output_dir, exist_ok=True)

cap = cv2.VideoCapture(video_path)

if not cap.isOpened():
    print("Error al abrir el video.")
    exit()

fps = cap.get(cv2.CAP_PROP_FPS)
total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
duration = total_frames / fps

print(f"Video cargado. FPS: {fps:.2f}, Duración: {duration:.2f} segundos, Total de frames: {total_frames}")

interval_seconds = 5
saved_count = 0
current_time = 0.0

while current_time < duration:
    # Setear la posición en milisegundos
    cap.set(cv2.CAP_PROP_POS_MSEC, current_time * 1000)
    ret, frame = cap.read()
    
    if not ret:
        break
    
    output_path = os.path.join(output_dir, f"frame_{saved_count:04d}.jpg")
    cv2.imwrite(output_path, frame)
    saved_count += 1
    
    # Avanzar el tiempo
    current_time += interval_seconds

cap.release()
print(f"Proceso finalizado. Se guardaron {saved_count} imágenes en '{output_dir}'.")
