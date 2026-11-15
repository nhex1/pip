import cv2
import os
import glob
import numpy as np

# ==========================================
# CONFIGURACIÓN
# ==========================================
# Carpeta de la toma que se va a anotar. Cada visita tiene la suya:
#   "capturas ferrogas"      la toma de las 14:33, ya anotada
#   "capturas ferrogas 09"   la visita de las 9:00
#   "capturas ferrogas 18"   la visita de las 18:00
#
# El anotador arranca en la primera imagen sin etiquetar de la carpeta,
# asi que el trabajo de cada toma se puede cortar y retomar.
CARPETA_DE_LA_TOMA = "capturas ferrogas 09"

dataset_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dataset", "raw", CARPETA_DE_LA_TOMA)

# Clases según lo solicitado
classes = ["Auto", "Colectivo", "Moto", "Ambulancia"]

# Colores para cada clase (en formato BGR)
colors = [
    (255, 50, 50),   # 0: Auto (Azul)
    (50, 255, 50),   # 1: Colectivo (Verde)
    (50, 50, 255),   # 2: Moto (Rojo)
    (0, 255, 255)    # 3: Ambulancia (Amarillo)
]

HUD_WIDTH = 450

# ==========================================
# ESTADO GLOBAL
# ==========================================
boxes = []             
drawing = False        
ix, iy = -1, -1        
temp_box = None        
current_class = 0      
max_x = 0  # Límite para evitar dibujar en el HUD

# ==========================================
# FUNCIONES YOLO
# ==========================================
def save_yolo(txt_path, img_w, img_h, boxes):
    if len(boxes) == 0:
        if os.path.exists(txt_path):
            os.remove(txt_path)
        return
        
    with open(txt_path, 'w') as f:
        for b in boxes:
            cls, x1, y1, x2, y2 = b
            dw = 1.0 / img_w
            dh = 1.0 / img_h
            x_center = (x1 + x2) / 2.0 * dw
            y_center = (y1 + y2) / 2.0 * dh
            w = abs(x2 - x1) * dw
            h = abs(y2 - y1) * dh
            
            x_center, y_center = max(0, min(x_center, 1)), max(0, min(y_center, 1))
            w, h = max(0, min(w, 1)), max(0, min(h, 1))
            
            f.write(f"{cls} {x_center:.6f} {y_center:.6f} {w:.6f} {h:.6f}\n")

def load_yolo(txt_path, img_w, img_h):
    loaded_boxes = []
    if os.path.exists(txt_path):
        with open(txt_path, 'r') as f:
            for line in f.readlines():
                parts = line.strip().split()
                if len(parts) == 5:
                    cls = int(parts[0])
                    x_center, y_center, w, h = map(float, parts[1:])
                    x1 = int((x_center - w/2) * img_w)
                    y1 = int((y_center - h/2) * img_h)
                    x2 = int((x_center + w/2) * img_w)
                    y2 = int((y_center + h/2) * img_h)
                    loaded_boxes.append((cls, x1, y1, x2, y2))
    return loaded_boxes

# ==========================================
# EVENTOS DEL MOUSE
# ==========================================
def mouse_callback(event, x, y, flags, param):
    global ix, iy, drawing, temp_box, boxes, current_class, max_x
    
    # Restringir x al límite de la imagen para que el mouse no afecte el HUD
    if max_x > 0:
        x = min(x, max_x - 1)
        
    if event == cv2.EVENT_LBUTTONDOWN:
        if x < max_x: 
            drawing = True
            ix, iy = x, y
            temp_box = (ix, iy, x, y)
            
    elif event == cv2.EVENT_MOUSEMOVE:
        if drawing:
            temp_box = (ix, iy, x, y)
            
    elif event == cv2.EVENT_LBUTTONUP:
        drawing = False
        if ix != -1 and iy != -1 and ix != x and iy != y:
            x1, x2 = min(ix, x), max(ix, x)
            y1, y2 = min(iy, y), max(iy, y)
            boxes.append((current_class, x1, y1, x2, y2))
        temp_box = None
        ix, iy = -1, -1

# ==========================================
# BUCLE PRINCIPAL
# ==========================================
def main():
    global boxes, current_class, temp_box, max_x

    image_paths = sorted(glob.glob(os.path.join(dataset_dir, "*.jpg")))
    if not image_paths:
        print(f"No se encontraron imágenes .jpg en {dataset_dir}")
        return

    cv2.namedWindow('Anotador Ferrogas', cv2.WINDOW_NORMAL | cv2.WINDOW_KEEPRATIO)
    # 1600 de ancho es un buen tamaño inicial, con 900 de alto. 
    # Al tener KEEPRATIO, OpenCV se encargará de no deformar la imagen.
    cv2.resizeWindow('Anotador Ferrogas', 1600, 900)
    cv2.setMouseCallback('Anotador Ferrogas', mouse_callback)

    total_imgs = len(image_paths)
    
    # Buscar automáticamente la primera imagen sin etiquetar
    img_idx = 0
    for i, path in enumerate(image_paths):
        txt_path = path.rsplit('.', 1)[0] + ".txt"
        if not os.path.exists(txt_path):
            img_idx = i
            break
            
    while img_idx < total_imgs:
        img_path = image_paths[img_idx]
        txt_path = img_path.rsplit('.', 1)[0] + ".txt"
        
        img = cv2.imread(img_path)
        if img is None:
            img_idx += 1
            continue
            
        img_h, img_w = img.shape[:2]
        max_x = img_w
        
        boxes = load_yolo(txt_path, img_w, img_h)
        
        while True:
            # Crear un canvas extendido para albergar el HUD a la derecha
            canvas = np.zeros((max(img_h, 500), img_w + HUD_WIDTH, 3), dtype=np.uint8)
            canvas[:img_h, :img_w] = img.copy()
            
            # Dibujar cajas ya guardadas en la sección de la imagen
            for b in boxes:
                cls, x1, y1, x2, y2 = b
                color = colors[cls]
                cv2.rectangle(canvas, (x1, y1), (x2, y2), color, 2)
                
                label = f"{classes[cls]}"
                (w, h), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
                cv2.rectangle(canvas, (x1, y1 - 25), (x1 + w, y1), color, -1)
                cv2.putText(canvas, label, (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,0,0), 2)
                
            # Dibujar caja temporal (mientras se arrastra)
            if drawing and temp_box is not None:
                x1, y1, x2, y2 = temp_box
                color = colors[current_class]
                cv2.rectangle(canvas, (x1, y1), (x2, y2), color, 2)
                label = f"{classes[current_class]}"
                cv2.putText(canvas, label, (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                
            # UI Text a dibujar en el HUD negro
            ui_text = [
                f"Imagen: {img_idx + 1}/{total_imgs}",
                f"Archivo: {os.path.basename(img_path)}",
                "",
                "--- CLASE ACTIVA ---",
                f"   [Tecla {current_class + 1}] {classes[current_class]}",
                "",
                "--- CONTROLES ---",
                "Teclas 1 a 4: Cambiar de clase",
                "Barra Espaciadora: Siguiente imagen",
                "Tecla 'A': Imagen anterior",
                "Tecla 'Z': Deshacer ultima caja",
                "Tecla 'C': Borrar todas cajas",
                "Tecla 'Q' / ESC: Guardar y Salir"
            ]
            
            y_offset = 50
            for i, text in enumerate(ui_text):
                txt_color = (255, 255, 255)
                # Resaltar la clase activa con su propio color
                if i == 4:
                    txt_color = colors[current_class]
                    
                cv2.putText(canvas, text, (img_w + 20, y_offset + i * 35), cv2.FONT_HERSHEY_SIMPLEX, 0.7, txt_color, 2)
                
            cv2.imshow('Anotador Ferrogas', canvas)
            
            key = cv2.waitKey(20) & 0xFF
            
            if key == 27 or key == ord('q'): 
                save_yolo(txt_path, img_w, img_h, boxes)
                return
            elif key == ord(' '): 
                save_yolo(txt_path, img_w, img_h, boxes)
                img_idx += 1
                break
            elif key == ord('a'): 
                save_yolo(txt_path, img_w, img_h, boxes)
                img_idx = max(0, img_idx - 1)
                break
            elif key in [ord('1'), ord('2'), ord('3'), ord('4')]:
                current_class = int(chr(key)) - 1
            elif key == ord('z'): 
                if boxes:
                    boxes.pop()
            elif key == ord('c'): 
                boxes = []

if __name__ == '__main__':
    main()
