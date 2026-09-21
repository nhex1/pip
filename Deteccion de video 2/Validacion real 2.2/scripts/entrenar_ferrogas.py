import os
from ultralytics import YOLO

def main():
    base = os.path.dirname(os.path.abspath(__file__))
    dataset_yaml = os.path.join(base, "..", "dataset", "yolo", "dataset_ferrogas.yaml")

    print("=" * 60)
    print("ENTRENAMIENTO YOLOv8 - MODELO EXCLUSIVO FERROGAS")
    print("=" * 60)

    # 1. Cargar el modelo base limpio (sin ningún entrenamiento previo de maquetas)
    print("1. Cargando el modelo base YOLOv8 Nano...")
    model = YOLO(os.path.join(base, "..", "modelos_base", "yolov8n.pt"))

    # 2. Iniciar el entrenamiento
    print(f"2. Iniciando entrenamiento usando el dataset: {dataset_yaml}")
    # Puedes ajustar los epochs a 100 si tienes tiempo, 50 es un buen comienzo para un test rápido
    results = model.train(
        data=dataset_yaml,
        epochs=50,
        imgsz=640,
        batch=8,
        project=os.path.join(base, "..", "resultados", "runs", "detect"),
        name='ferrogas_model',
        exist_ok=True,
    )

    print("\n" + "=" * 60)
    print("¡ENTRENAMIENTO FINALIZADO EXITOSAMENTE!")
    print("=" * 60)

    # Indicar dónde quedó el modelo
    best_weights = os.path.join(base, "..", "resultados", "runs", "detect", "ferrogas_model", "weights", "best.pt")
    print(f"Tu nuevo modelo entrenado se encuentra en:\n{os.path.abspath(best_weights)}")

if __name__ == "__main__":
    main()
