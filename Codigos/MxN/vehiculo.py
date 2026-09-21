import pygame
import random
import configuracion

class Auto:
    def __init__(self, direccion, indice_calle):
        self.direccion = direccion        # 'V' (Vertical) o 'H' (Horizontal)
        self.indice_calle = indice_calle  # Número de carril
        self.velocidad = 0
        
        self.velocidad_maxima = random.uniform(configuracion.VELOCIDAD_MIN, configuracion.VELOCIDAD_MAX) 
        self.cruzo = False                
        self.tiempo_espera = 0.0
        self.tiempo_embotellamiento = 0.0
        self.sufrio_embotellamiento = False
        
        self.color = (random.randint(100, 255), random.randint(100, 255), random.randint(100, 255))

        if self.direccion == 'V': 
            self.ancho = configuracion.TAMANIO_AUTO_V[0]
            self.alto = configuracion.TAMANIO_AUTO_V[1]
            self.x = float(configuracion.CALLES_V[indice_calle] + (configuracion.ANCHO_CARRIL - self.ancho) // 2)
            self.y = float(-self.alto) 
            
        elif self.direccion == 'H': 
            self.ancho = configuracion.TAMANIO_AUTO_H[0]
            self.alto = configuracion.TAMANIO_AUTO_H[1]
            self.x = float(configuracion.HUD_WIDTH - self.ancho) 
            self.y = float(configuracion.CALLES_H[indice_calle] + (configuracion.ANCHO_CARRIL - self.alto) // 2)

    def mover(self, autos_en_mi_calle, matrices_X_v, matrices_X_h, estados_semaforos):
        velocidad_objetivo = self.velocidad_maxima
        
        # 1. ESCANEAR HACIA ADELANTE
        proxima_linea_freno = float('inf')
        indice_cruce_actual = -1
        
        if self.direccion == 'V':
            for indice, posicion_y in enumerate(configuracion.CALLES_H):
                if self.y + self.alto <= posicion_y: 
                    indice_cruce_actual = indice
                    proxima_linea_freno = posicion_y - 4 - self.alto
                    break
                    
        elif self.direccion == 'H':
            for indice, posicion_x in enumerate(configuracion.CALLES_V):
                if self.x + self.ancho <= posicion_x: 
                    indice_cruce_actual = indice
                    proxima_linea_freno = posicion_x - 4 - self.ancho
                    break

        # 2. LEER LUZ DEL SEMÁFORO
        esta_en_rojo = False
        
        if indice_cruce_actual != -1:
            if self.direccion == 'V':
                estado_luz = estados_semaforos[indice_cruce_actual][self.indice_calle]['estado']
                if estado_luz != 'V_VERDE': 
                    esta_en_rojo = True
                    
            elif self.direccion == 'H':
                estado_luz = estados_semaforos[self.indice_calle][indice_cruce_actual]['estado']
                if estado_luz != 'H_VERDE': 
                    esta_en_rojo = True

        # 3. RESTRICCIÓN MACROSCÓPICA (Anti-Spillback)
        antes_de_la_linea = False
        if self.direccion == 'V' and self.y <= proxima_linea_freno: antes_de_la_linea = True
        if self.direccion == 'H' and self.x <= proxima_linea_freno: antes_de_la_linea = True

        bloqueado_por_spillback = False

        if esta_en_rojo == False and indice_cruce_actual != -1 and antes_de_la_linea == True:
            # En MxN, si el cruce no es el último, miramos el estado de la cola en la siguiente intersección
            # Para 'V': El cruce es "indice_cruce_actual" (fila). El siguiente es "indice_cruce_actual + 1".
            if self.direccion == 'V':
                if indice_cruce_actual < configuracion.N_GLOBAL - 1:
                    if matrices_X_v[indice_cruce_actual + 1, self.indice_calle] >= configuracion.MAX_AUTOS_V:
                        esta_en_rojo = True
                        bloqueado_por_spillback = True
                        
            elif self.direccion == 'H':
                if indice_cruce_actual < configuracion.M_GLOBAL - 1:
                    if matrices_X_h[self.indice_calle, indice_cruce_actual + 1] >= configuracion.MAX_AUTOS_H:
                        esta_en_rojo = True
                        bloqueado_por_spillback = True

        # 4. FRENADO MICROSCÓPICO
        distancia_mas_cercana = float('inf') 
        
        if self.direccion == 'V':
            for otro_auto in autos_en_mi_calle:
                if self.y < otro_auto.y: 
                    distancia = otro_auto.y - (self.y + self.alto) 
                    if distancia < distancia_mas_cercana: 
                        distancia_mas_cercana = distancia 

            if esta_en_rojo == True and self.y <= proxima_linea_freno:
                distancia_al_freno = proxima_linea_freno - self.y
                if distancia_al_freno < distancia_mas_cercana: 
                    distancia_mas_cercana = distancia_al_freno
                
            if distancia_mas_cercana < (velocidad_objetivo + configuracion.DISTANCIA_SEGURA):
                velocidad_objetivo = max(0.0, distancia_mas_cercana - configuracion.DISTANCIA_SEGURA)
                
            self.y += velocidad_objetivo

        elif self.direccion == 'H':
            for otro_auto in autos_en_mi_calle:
                if self.x < otro_auto.x:
                    distancia = otro_auto.x - (self.x + self.ancho) 
                    if distancia < distancia_mas_cercana: 
                        distancia_mas_cercana = distancia

            if esta_en_rojo == True and self.x <= proxima_linea_freno:
                distancia_al_freno = proxima_linea_freno - self.x
                if distancia_al_freno < distancia_mas_cercana: 
                    distancia_mas_cercana = distancia_al_freno
                
            if distancia_mas_cercana < (velocidad_objetivo + configuracion.DISTANCIA_SEGURA):
                velocidad_objetivo = max(0.0, distancia_mas_cercana - configuracion.DISTANCIA_SEGURA)
                
            self.x += velocidad_objetivo

        # 5. ACTUALIZAR ESTADOS
        self.velocidad = velocidad_objetivo
        
        if self.velocidad < 0.01:
            self.tiempo_espera += 1.0 / configuracion.FPS
            if bloqueado_por_spillback:
                self.tiempo_embotellamiento += 1.0 / configuracion.FPS
                self.sufrio_embotellamiento = True
            
        if self.direccion == 'V' and self.y > configuracion.ALTO:
            self.cruzo = True
        elif self.direccion == 'H' and self.x > configuracion.ANCHO:
            self.cruzo = True

    def dibujar(self, superficie):
        pygame.draw.rect(superficie, self.color, (int(self.x), int(self.y), self.ancho, self.alto))
