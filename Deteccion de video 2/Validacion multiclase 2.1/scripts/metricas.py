# -*- coding: utf-8 -*-
"""
metricas.py
-----------
Calcula las metricas de una red ya entrenada, siempre de la misma manera.

Este es el punto clave de la comparacion: TODAS las redes pasan por aca,
tanto las de Ultralytics como las de Torchvision. Si cada libreria calculara
sus propias metricas por su cuenta, los numeros de la tabla final no serian
estrictamente comparables entre si, porque cada una implementa el calculo
con pequenas diferencias. Midiendo a todas con la misma vara, la unica
diferencia que queda entre dos filas de la tabla es la red en si misma.

Sobre el umbral de confianza
----------------------------
Una deteccion viene acompanada de un numero entre 0 y 1 que indica cuanta
confianza tiene la red en ella. Para contar aciertos y errores hay que fijar
a partir de que valor se considera valida.

Ese umbral NO se puede fijar en un valor unico para todas las arquitecturas.
Cada red calibra su confianza en una escala propia: una puede emitir sus
aciertos con valores alrededor de 0,9 y otra, igual de acertada, alrededor
de 0,3. Un umbral fijo castigaria a la segunda por como calibra y no por
como detecta, que es justamente el error que este modulo trata de evitar.

Por eso, para cada red se prueban todos los umbrales posibles y se informa
el mejor punto de operacion que esa red puede alcanzar (el que maximiza el
balance entre precision y recall). El umbral elegido se informa junto con
las metricas, de modo que quede explicito en que condicion se midio.
"""

# time: para cronometrar cuanto tarda cada red en predecir sobre una imagen.
import time

# torch: tensores y operaciones numericas generales.
# torchvision: se usa aca puntualmente por su funcion box_iou, que calcula la
# superposicion entre cajas.
# MeanAveragePrecision (de torchmetrics): implementacion estandar del calculo
# de mAP, la misma que usan los benchmarks de deteccion de objetos.
import torch
import torchvision
from torchmetrics.detection import MeanAveragePrecision

# modelos: aporta la funcion predecir() (que corre cualquier red de manera
# uniforme) y los datos del dataset (rutas de imagenes, lista de clases).
import modelos


# Superposicion minima entre la caja predicha y la real para considerarla acierto
UMBRAL_DE_SUPERPOSICION = 0.5

# Umbrales de confianza que se prueban para buscar el mejor punto de operacion
UMBRAL_MINIMO = 0.05
UMBRAL_MAXIMO = 0.95
PASO_DE_UMBRAL = 0.05

# Nombres de las carpetas de cada particion del dataset, iguales a los que
# escribio preparacion_dataset.py.
NOMBRE_PARTICION_VALIDACION = "20% validacion"
NOMBRE_PARTICION_ENTRENAMIENTO = "80% entrenamiento"


def leer_verdad_de_imagen(ruta_imagen):
    """Devuelve las cajas y clases reales (las anotadas a mano) de una imagen."""
    # Se necesita el tamano real de la imagen para poder pasar las cajas de
    # la etiqueta (normalizadas de 0 a 1) a pixeles, igual que se hace al
    # armar el dataset de Torchvision.
    tensor = modelos.cargar_imagen_como_tensor(ruta_imagen)
    alto_imagen = tensor.shape[1]
    ancho_imagen = tensor.shape[2]

    ruta_etiqueta = modelos.ruta_etiqueta_de_imagen(ruta_imagen)
    # leer_etiqueta_yolo ya devuelve las clases corridas en uno (por la
    # convencion de Torchvision, donde el cero es el fondo).
    cajas, clases = modelos.leer_etiqueta_yolo(ruta_etiqueta, ancho_imagen, alto_imagen)

    cajas_tensor = torch.tensor(cajas, dtype=torch.float32).reshape(-1, 4)
    # Las clases se devuelven empezando en cero, igual que las predicciones
    clases_tensor = torch.tensor(clases, dtype=torch.int64) - 1

    return cajas_tensor, clases_tensor


def contar_aciertos(cajas_predichas, clases_predichas, cajas_reales, clases_reales):
    """
    Compara las detecciones de la red contra las cajas reales de una imagen y
    cuenta aciertos, falsas alarmas y objetos que se le escaparon.

    El criterio es el habitual: una deteccion acierta si es de la misma clase
    que un objeto real, se superpone con el lo suficiente, y ese objeto real
    todavia no fue reclamado por otra deteccion mejor.
    """
    aciertos = 0
    falsas_alarmas = 0

    # reales_ya_usados lleva registro de que objetos reales ya fueron
    # emparejados con alguna deteccion, para que un mismo objeto real no
    # pueda contar como acierto dos veces (por ejemplo, si la red predijo
    # dos cajas superpuestas sobre el mismo vehiculo).
    cantidad_real = cajas_reales.shape[0]
    reales_ya_usados = []
    indice = 0
    while indice < cantidad_real:
        reales_ya_usados.append(False)
        indice = indice + 1

    # box_iou (Intersection over Union) calcula, para cada par posible entre
    # una caja predicha y una caja real, que fraccion de su area combinada
    # esta superpuesta: 0 significa que no se tocan, 1 que son identicas. El
    # resultado es una matriz con una fila por cada deteccion y una columna
    # por cada objeto real.
    if cajas_predichas.shape[0] > 0 and cantidad_real > 0:
        superposiciones = torchvision.ops.box_iou(cajas_predichas, cajas_reales)
    else:
        superposiciones = None

    # Se recorre cada deteccion y se busca, entre los objetos reales de su
    # misma clase que todavia no fueron reclamados, aquel con el que tiene
    # mayor superposicion.
    indice_prediccion = 0
    while indice_prediccion < cajas_predichas.shape[0]:
        mejor_indice_real = -1
        mejor_superposicion = 0.0

        indice_real = 0
        while indice_real < cantidad_real:
            if reales_ya_usados[indice_real]:
                # Este objeto real ya fue asignado a otra deteccion mejor.
                indice_real = indice_real + 1
                continue

            if int(clases_predichas[indice_prediccion]) != int(clases_reales[indice_real]):
                # No sirve como candidato si la clase no coincide, aunque
                # las cajas se superpongan.
                indice_real = indice_real + 1
                continue

            valor = float(superposiciones[indice_prediccion][indice_real])
            if valor > mejor_superposicion:
                mejor_superposicion = valor
                mejor_indice_real = indice_real

            indice_real = indice_real + 1

        # La deteccion se cuenta como acierto solo si encontro un objeto
        # real candidato Y la superposicion con ese objeto alcanza el umbral
        # minimo exigido (UMBRAL_DE_SUPERPOSICION). Si no, es una falsa
        # alarma: la red "vio" algo que no correspondia a ningun objeto real.
        if mejor_indice_real >= 0 and mejor_superposicion >= UMBRAL_DE_SUPERPOSICION:
            aciertos = aciertos + 1
            reales_ya_usados[mejor_indice_real] = True
        else:
            falsas_alarmas = falsas_alarmas + 1

        indice_prediccion = indice_prediccion + 1

    # Los objetos reales que nunca fueron reclamados por ninguna deteccion
    # son los que la red se "perdio".
    objetos_perdidos = 0
    indice = 0
    while indice < cantidad_real:
        if not reales_ya_usados[indice]:
            objetos_perdidos = objetos_perdidos + 1
        indice = indice + 1

    return aciertos, falsas_alarmas, objetos_perdidos


def filtrar_por_confianza(cajas, confianzas, clases, umbral):
    """Deja solo las detecciones que superan el umbral de confianza indicado."""
    cajas_filtradas = []
    clases_filtradas = []

    # Se recorren las tres listas en paralelo por indice (cajas, confianzas y
    # clases corresponden todas a la misma deteccion en la misma posicion) y
    # se descarta cualquier deteccion cuya confianza no alcance el umbral que
    # se este probando.
    indice = 0
    while indice < len(confianzas):
        if float(confianzas[indice]) >= umbral:
            cajas_filtradas.append(cajas[indice].tolist())
            clases_filtradas.append(int(clases[indice]))
        indice = indice + 1

    # El resultado se vuelve a convertir a tensores porque contar_aciertos
    # espera trabajar con tensores (por ejemplo, para poder llamar a
    # torchvision.ops.box_iou). reshape(-1, 4) garantiza que el tensor tenga
    # la forma correcta (una fila de 4 valores por caja) incluso cuando la
    # lista queda vacia.
    cajas_tensor = torch.tensor(cajas_filtradas, dtype=torch.float32).reshape(-1, 4)
    clases_tensor = torch.tensor(clases_filtradas, dtype=torch.int64)

    return cajas_tensor, clases_tensor


def medir_en_un_umbral(predicciones, verdades, umbral):
    """
    Aplica un umbral de confianza a todas las imagenes y devuelve la precision,
    el recall y el F1 que la red alcanza en ese punto de operacion.
    """
    total_aciertos = 0
    total_falsas_alarmas = 0
    total_perdidos = 0

    # Se acumulan los aciertos, falsas alarmas y objetos perdidos de todas
    # las imagenes de la particion, no imagen por imagen, porque precision y
    # recall se calculan sobre el conjunto completo.
    indice = 0
    while indice < len(predicciones):
        cajas, confianzas, clases = predicciones[indice]
        cajas_reales, clases_reales = verdades[indice]

        cajas_filtradas, clases_filtradas = filtrar_por_confianza(
            cajas, confianzas, clases, umbral
        )
        aciertos, falsas_alarmas, perdidos = contar_aciertos(
            cajas_filtradas, clases_filtradas, cajas_reales, clases_reales
        )

        total_aciertos = total_aciertos + aciertos
        total_falsas_alarmas = total_falsas_alarmas + falsas_alarmas
        total_perdidos = total_perdidos + perdidos
        indice = indice + 1

    # Precision responde: "de todo lo que la red dijo que era un objeto,
    # cuanto era realmente un objeto". Penaliza las falsas alarmas.
    if total_aciertos + total_falsas_alarmas > 0:
        precision = total_aciertos / (total_aciertos + total_falsas_alarmas)
    else:
        precision = 0.0

    # Recall responde: "de todos los objetos que realmente estaban, cuantos
    # encontro la red". Penaliza los objetos perdidos.
    if total_aciertos + total_perdidos > 0:
        recall = total_aciertos / (total_aciertos + total_perdidos)
    else:
        recall = 0.0

    # F1 combina precision y recall en un solo numero: es su media armonica,
    # que castiga fuerte cuando una de las dos es muy baja aunque la otra sea
    # alta. Sirve para comparar puntos de operacion sin tener que mirar dos
    # numeros por separado.
    if precision + recall > 0:
        f1 = 2.0 * precision * recall / (precision + recall)
    else:
        f1 = 0.0

    resultado = {}
    resultado["umbral"] = umbral
    resultado["precision"] = precision
    resultado["recall"] = recall
    resultado["f1"] = f1
    resultado["aciertos"] = total_aciertos
    resultado["falsas_alarmas"] = total_falsas_alarmas
    resultado["objetos_perdidos"] = total_perdidos

    return resultado


def buscar_mejor_umbral(predicciones, verdades):
    """
    Recorre todos los umbrales de confianza posibles y devuelve el punto de
    operacion en el que la red alcanza su mejor equilibrio entre precision y
    recall. Asi cada arquitectura se informa en su mejor condicion, sin que
    la comparacion dependa de como calibra su confianza.
    """
    mejor_resultado = None
    umbral = UMBRAL_MINIMO

    # Se prueba cada umbral de confianza posible, de UMBRAL_MINIMO a
    # UMBRAL_MAXIMO en pasos de PASO_DE_UMBRAL, y se conserva el que dio
    # mejor F1. El "+ 0.0001" es una tolerancia para que el ultimo umbral
    # (0.95) no se pierda por errores diminutos de redondeo binario al sumar
    # 0.05 varias veces seguidas.
    while umbral <= UMBRAL_MAXIMO + 0.0001:
        resultado = medir_en_un_umbral(predicciones, verdades, umbral)

        if mejor_resultado is None or resultado["f1"] > mejor_resultado["f1"]:
            mejor_resultado = resultado

        umbral = umbral + PASO_DE_UMBRAL

    return mejor_resultado


def extraer_ap_por_clase(resultado_por_clase):
    """
    Arma un diccionario con el AP50 de cada clase por separado. Interesa sobre
    todo la clase ambulancia, que es la que dispara la interrupcion de
    prioridad del sistema de control: una red puede tener buen promedio
    general y aun asi detectar mal esa clase en particular.
    """
    ap_por_clase = {}

    if "classes" not in resultado_por_clase:
        # torchmetrics no incluye esta clave si no hubo ninguna clase para
        # informar (por ejemplo, si la particion no tuviera objetos).
        return ap_por_clase

    # torchmetrics devuelve dos listas paralelas: "classes" con el numero de
    # cada clase que aparecio, y "map_per_class" con el AP50 de esa clase en
    # la misma posicion. Por eso se recorren juntas, indice a indice.
    indices = resultado_por_clase["classes"].tolist()
    valores = resultado_por_clase["map_per_class"].tolist()

    posicion = 0
    while posicion < len(indices):
        indice_clase = int(indices[posicion])
        if 0 <= indice_clase < len(modelos.LISTA_DE_CLASES):
            nombre_clase = modelos.LISTA_DE_CLASES[indice_clase]
            valor = float(valores[posicion])
            # torchmetrics devuelve -1 como valor centinela cuando una clase
            # no tuvo ninguna deteccion para evaluar; se lo interpreta como
            # el peor resultado posible, un AP50 de 0.
            if valor < 0:
                valor = 0.0
            ap_por_clase["ap50_" + nombre_clase] = round(valor, 4)
        posicion = posicion + 1

    # Las clases que la red no detecto nunca no aparecen en el resultado
    for nombre_clase in modelos.LISTA_DE_CLASES:
        if "ap50_" + nombre_clase not in ap_por_clase:
            ap_por_clase["ap50_" + nombre_clase] = 0.0

    return ap_por_clase


def evaluar(nombre, modelo_entrenado, nombre_particion=NOMBRE_PARTICION_VALIDACION):
    """
    Recorre todas las imagenes de una particion, corre la red sobre cada una y
    devuelve un diccionario con todas sus metricas.

    Por defecto mide sobre la particion de validacion, que son las imagenes que
    la red nunca vio. Si se le indica la particion de entrenamiento, mide sobre
    las imagenes con las que la red aprendio: ese resultado no representa su
    capacidad de detectar, sino cuanto logro absorber de esos datos, y sirve
    como referencia superior contra la cual comparar.
    """
    rutas = modelos.listar_imagenes(nombre_particion)

    # MeanAveragePrecision (de la libreria torchmetrics) calcula el mAP de la
    # misma forma en que lo hacen los benchmarks estandar de deteccion de
    # objetos (como COCO), sin importar de que libreria vinieron las
    # predicciones. Se usan dos calculadores separados porque cada uno arma
    # un resumen distinto:
    #   - calculador_general: el mAP habitual, promediado en varios umbrales
    #     de superposicion (mAP50-95) y en el umbral 0.5 (mAP50).
    #   - calculador_por_clase: el AP50 desglosado clase por clase
    #     (class_metrics=True), evaluado solo en el umbral de superposicion
    #     0.5, que es el que interesa reportar por separado para saber, por
    #     ejemplo, que tan bien se detecta especificamente la ambulancia.
    calculador_general = MeanAveragePrecision(box_format="xyxy", iou_type="bbox")
    calculador_por_clase = MeanAveragePrecision(
        box_format="xyxy", iou_type="bbox", iou_thresholds=[0.5], class_metrics=True
    )

    predicciones = []
    verdades = []
    suma_de_tiempos = 0.0

    # Se recorre cada imagen de la particion una sola vez: en esa misma
    # pasada se mide el tiempo de inferencia, se alimentan los calculadores
    # de mAP, y se guardan las predicciones y las verdades para poder
    # despues probar todos los umbrales de confianza sin tener que volver a
    # correr la red (eso es lo que hace buscar_mejor_umbral).
    for ruta_imagen in rutas:
        inicio = time.perf_counter()
        cajas, confianzas, clases = modelos.predecir(nombre, modelo_entrenado, ruta_imagen)
        fin = time.perf_counter()
        suma_de_tiempos = suma_de_tiempos + (fin - inicio)

        cajas_reales, clases_reales = leer_verdad_de_imagen(ruta_imagen)

        # torchmetrics espera que cada prediccion y cada verdad se le pasen
        # como un diccionario con estas claves puntuales.
        prediccion_para_map = {
            "boxes": cajas,
            "scores": confianzas,
            "labels": clases,
        }
        verdad_para_map = {
            "boxes": cajas_reales,
            "labels": clases_reales,
        }

        # update() va acumulando los resultados imagen por imagen; el calculo
        # final del mAP recien se hace al llamar a compute(), una vez
        # procesadas todas las imagenes de la particion.
        calculador_general.update([prediccion_para_map], [verdad_para_map])
        calculador_por_clase.update([prediccion_para_map], [verdad_para_map])

        predicciones.append((cajas, confianzas, clases))
        verdades.append((cajas_reales, clases_reales))

    resultado_general = calculador_general.compute()
    resultado_por_clase = calculador_por_clase.compute()

    # A diferencia del mAP (que evalua a la red en todos los umbrales de
    # confianza a la vez), precision, recall y F1 dependen de un umbral
    # puntual. Por eso se buscan aparte, probando todos los umbrales
    # posibles sobre las mismas predicciones ya calculadas.
    mejor_punto = buscar_mejor_umbral(predicciones, verdades)

    # El tiempo de inferencia se informa como promedio por imagen (en
    # milisegundos) y tambien como fotogramas por segundo (FPS), que es la
    # unidad mas intuitiva para pensar si una red podria correr en video en
    # tiempo real.
    milisegundos_por_imagen = (suma_de_tiempos / len(rutas)) * 1000.0
    if milisegundos_por_imagen > 0:
        fotogramas_por_segundo = 1000.0 / milisegundos_por_imagen
    else:
        fotogramas_por_segundo = 0.0

    # Se arma el diccionario final con todo lo calculado en esta funcion,
    # que es lo que terminan guardando entrenamiento_modelos.py,
    # recalcular_metricas.py y analisis_sobreajuste.py en metricas.json.
    metricas = {}
    metricas["red"] = nombre
    metricas["libreria"] = modelos.obtener_libreria(nombre)
    # "map_50" y "map" son las claves con las que torchmetrics devuelve,
    # respectivamente, el mAP calculado solo en el umbral de superposicion
    # 0.5 y el mAP promediado en varios umbrales de superposicion (de 0.5 a
    # 0.95). Se redondea a 4 decimales para que los numeros queden legibles
    # en la planilla final.
    metricas["mAP50"] = round(float(resultado_general["map_50"]), 4)
    metricas["mAP50_95"] = round(float(resultado_general["map"]), 4)
    # Estos valores vienen del mejor punto de operacion encontrado por
    # buscar_mejor_umbral.
    metricas["precision"] = round(mejor_punto["precision"], 4)
    metricas["recall"] = round(mejor_punto["recall"], 4)
    metricas["f1"] = round(mejor_punto["f1"], 4)
    metricas["umbral_optimo"] = round(mejor_punto["umbral"], 2)
    metricas["aciertos"] = mejor_punto["aciertos"]
    metricas["falsas_alarmas"] = mejor_punto["falsas_alarmas"]
    metricas["objetos_perdidos"] = mejor_punto["objetos_perdidos"]

    # Se agrega el AP50 de cada clase por separado (ambulancia, auto,
    # camion) como claves sueltas del mismo diccionario.
    ap_por_clase = extraer_ap_por_clase(resultado_por_clase)
    for clave in ap_por_clase:
        metricas[clave] = ap_por_clase[clave]

    metricas["ms_por_imagen"] = round(milisegundos_por_imagen, 1)
    metricas["fps"] = round(fotogramas_por_segundo, 1)
    # Se deja constancia de sobre que particion se midio y cuantas imagenes
    # tenia, para que quede documentado junto con el resto de los numeros.
    metricas["particion"] = nombre_particion
    metricas["imagenes_validacion"] = len(rutas)

    return metricas
