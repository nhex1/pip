import os
import shutil
import random
import glob

def main():
    base = os.path.dirname(os.path.abspath(__file__))
    source_dir = os.path.join(base, "..", "dataset", "raw", "capturas ferrogas")
    dest_dir = os.path.join(base, "..", "dataset", "yolo")
    
    # Crear carpetas YOLO
    folders = [
        "images/train",
        "images/val",
        "labels/train",
        "labels/val"
    ]
    
    for f in folders:
        os.makedirs(os.path.join(dest_dir, f), exist_ok=True)
        
    print(f"Buscando imágenes en {source_dir}...")
    
    # Buscar todas las imágenes
    image_paths = sorted(glob.glob(os.path.join(source_dir, "*.jpg")))
    
    valid_data = []
    
    # Solo usaremos las imágenes que tienen un .txt (anotación) con contenido
    for img_path in image_paths:
        txt_path = img_path.rsplit('.', 1)[0] + ".txt"
        
        # Verificar que el .txt existe y no está vacío
        if os.path.exists(txt_path) and os.path.getsize(txt_path) > 0:
            valid_data.append((img_path, txt_path))
            
    total_valid = len(valid_data)
    print(f"Se encontraron {total_valid} imágenes con etiquetas válidas.")
    
    if total_valid == 0:
        print("No hay imágenes etiquetadas para preparar.")
        return
        
    # Mezclar aleatoriamente
    random.seed(42)  # Semilla fija para reproducibilidad
    random.shuffle(valid_data)
    
    # División 80% train, 20% val
    split_idx = int(total_valid * 0.8)
    train_data = valid_data[:split_idx]
    val_data = valid_data[split_idx:]
    
    print(f"Separando: {len(train_data)} para entrenamiento y {len(val_data)} para validación.")
    
    # Función para copiar archivos
    def copy_files(data_list, subset):
        for img_p, txt_p in data_list:
            base_name = os.path.basename(img_p)
            txt_name = os.path.basename(txt_p)
            
            shutil.copy(img_p, os.path.join(dest_dir, "images", subset, base_name))
            shutil.copy(txt_p, os.path.join(dest_dir, "labels", subset, txt_name))
            
    print("Copiando archivos de entrenamiento...")
    copy_files(train_data, "train")
    
    print("Copiando archivos de validación...")
    copy_files(val_data, "val")
    
    print(f"¡Listo! El dataset YOLO se guardó en: {dest_dir}")

if __name__ == "__main__":
    main()
