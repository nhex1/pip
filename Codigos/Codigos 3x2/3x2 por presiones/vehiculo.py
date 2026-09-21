import pygame
import random
from configuracion import *

class Auto:
    def __init__(self, direccion, indice_calle):
        self.direccion = direccion        
        self.indice_calle = indice_calle  
        self.velocidad = 0
        self.velocidad_maxima = random.uniform(1.2, 1.8) 
        self.cruzo = False                
        self.tiempo_espera = 0.0        
        self.color = (random.randint(100, 255), random.randint(100, 255), random.randint(100, 255))

        if self.direccion == 'V': 
            self.ancho = TAMANIO_AUTO_V[0]
            self.alto = TAMANIO_AUTO_V[1]
            self.x = float(CALLES_V[indice_calle] + (ANCHO_CARRIL - self.ancho) // 2)
            self.y = float(-self.alto) 
            
        elif self.direccion == 'H': 
            self.ancho = TAMANIO_AUTO_H[0]
            self.alto = TAMANIO_AUTO_H[1]
            self.x = float(-self.ancho) 
            self.y = float(CALLES_H[indice_calle] + (ANCHO_CARRIL - self.alto) // 2)

    def mover(self, autos_en_mi_calle, matrices_X_v, matrices_X_h, estados_semaforos):
        velocidad_objetivo = self.velocidad_maxima
        
        # 1. Escanear hacia adelante
        proxima_linea_freno = float('inf')
        indice_cruce_actual = -1
        
        if self.direccion == 'V':
            for indice, posicion_y in enumerate(CALLES_H):
                if self.y + self.alto <= posicion_y: 
                    indice_cruce_actual = indice
                    proxima_linea_freno = posicion_y - 4 - self.alto
                    break
                    
        elif self.direccion == 'H':
            for indice, posicion_x in enumerate(CALLES_V):
                if self.x + self.ancho <= posicion_x: 
                    indice_cruce_actual = indice
                    proxima_linea_freno = posicion_x - 4 - self.ancho
                    break

        # 2. Leer estado del semáforo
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

        # 3. Anti-Spillback (No avanzar si la cuadra siguiente está llena)
        antes_de_la_linea = False
        if self.direccion == 'V' and self.y <= proxima_linea_freno: 
            antes_de_la_linea = True
        if self.direccion == 'H' and self.x <= proxima_linea_freno: 
            antes_de_la_linea = True

        if esta_en_rojo == False and indice_cruce_actual != -1 and antes_de_la_linea == True:
            if self.direccion == 'V':
                if indice_cruce_actual == 0:
                    if matrices_X_v[1, self.indice_calle] >= MAX_AUTOS_POR_CUADRA:
                        esta_en_rojo = True
            elif self.direccion == 'H':
                if indice_cruce_actual == 0:
                    if matrices_X_h[self.indice_calle, 1] >= MAX_AUTOS_POR_CUADRA:
                        esta_en_rojo = True
                elif indice_cruce_actual == 1:
                    if matrices_X_h[self.indice_calle, 2] >= MAX_AUTOS_POR_CUADRA:
                        esta_en_rojo = True

        # 4. Frenado Físico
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
                
            if distancia_mas_cercana < (velocidad_objetivo + DISTANCIA_SEGURA):
                velocidad_objetivo = max(0.0, distancia_mas_cercana - DISTANCIA_SEGURA)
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
                
            if distancia_mas_cercana < (velocidad_objetivo + DISTANCIA_SEGURA):
                velocidad_objetivo = max(0.0, distancia_mas_cercana - DISTANCIA_SEGURA)
            self.x += velocidad_objetivo

        # 5. Salida del sistema
        self.velocidad = velocidad_objetivo
        
        if self.velocidad < 0.1:
            self.tiempo_espera += 1.0 / 60.0
            
        if self.direccion == 'V' and self.y > ALTO:
            self.cruzo = True
        elif self.direccion == 'H' and self.x > ANCHO:
            self.cruzo = True

    def dibujar(self, superficie):
        pygame.draw.rect(superficie, self.color, (int(self.x), int(self.y), self.ancho, self.alto))