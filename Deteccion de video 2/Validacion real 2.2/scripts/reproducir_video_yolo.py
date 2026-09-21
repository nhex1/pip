import cv2
from ultralytics import YOLO
import time
import os

def main():
    # 1. Definir rutas
    base = os.path.dirname(os.path.abspath(__file__))
    video_path = os.path.join(base, "..", "dataset", "raw", "WIN_20260810_14_33_26_Pro.mp4")

    # ATENCION: Apuntando al modelo de Ferrogas que se va a generar
    # Si al ejecutar el script de video lanza error, es porque falta entrenarlo primero.
    model_path = os.path.join(base, "..", "resultados", "runs", "detect", "ferrogas_model", "weights", "best.pt")

    # 2. Cargar modelo
    if not os.path.exists(model_path):
        print(f"Error: No se encontró el modelo en {model_path}")
        return

    print(f"Cargando modelo YOLO desde: {model_path}")
    model = YOLO(model_path)

    # 3. Inicializar el video
    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        print(f"Error: No se pudo abrir el video en {video_path}")
        return

    print("Video cargado correctamente. Presiona 'q' o 'ESC' para salir.")

    prev_time = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Fin del video o error al leer el frame.")
            # Si quieres que se repita en bucle, descomenta estas lineas:
            # cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            # continue
            break

        # 4. Ejecutar inferencia YOLO
        results = model(frame, conf=0.4, verbose=False)

        # 5. Obtener la imagen con los bounding boxes dibujados por YOLO
        annotated_frame = results[0].plot()

        # Contar objetos detectados
        boxes = results[0].boxes
        count = len(boxes) if boxes is not None else 0

        # 6. Calcular y mostrar FPS
        curr_time = time.time()
        fps = 1 / (curr_time - prev_time) if (curr_time - prev_time) > 0 else 0
        prev_time = curr_time

        # Dibujar estadísticas en pantalla
        cv2.putText(annotated_frame, f"Detectados: {count}", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        cv2.putText(annotated_frame, f"FPS: {fps:.1f}", (20, 80),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)

        # 7. Mostrar el frame
        cv2.namedWindow("Prueba YOLO - Video", cv2.WINDOW_NORMAL)
        cv2.resizeWindow("Prueba YOLO - Video", 1280, 720)
        cv2.imshow("Prueba YOLO - Video", annotated_frame)

        # Pausar un poco para que no pase demasiado rapido (opcional)
        # y escuchar la tecla de salida
        key = cv2.waitKey(20) & 0xFF
        if key == ord('q') or key == 27:
            break

    # Liberar el video y cerrar ventanas
    cap.release()
    cv2.destroyAllWindows()
    print("Programa finalizado.")

if __name__ == "__main__":
    main()
