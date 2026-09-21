import pygame
import random
from configuracion import *

class Auto:
    def __init__(self, direccion):
        self.direccion = direccion      # 'V' (Vertical / Norte) o 'H' (Horizontal / Oeste)
        self.velocidad = 0
        self.velocidad_maxima = 1.5 
        self.tiempo_espera = 0          # Acumulador de segundos de demora
        self.cruzo = False              # Bandera para saber si ya pasó el cruce
        
        # Color aleatorio al nacer (El controlador lo cambiará a negro cuando le dé permiso)
        self.color = (random.randint(100, 255), random.randint(100, 255), random.randint(100, 255))

        # -------------------------------------------------------------
        # POSICIONAMIENTO INICIAL
        # -------------------------------------------------------------
        if self.direccion == 'V': 
            self.ancho = TAMANIO_AUTO[0]
            self.alto = TAMANIO_AUTO[1]
            self.x = float(CENTRO_X - self.ancho // 2)
            self.y = float(-self.alto)
            
        elif self.direccion == 'H': 
            self.ancho = TAMANIO_AUTO[1]
            self.alto = TAMANIO_AUTO[0]
            self.x = float(-self.ancho)
            self.y = float(CENTRO_Y - self.alto // 2)

    def mover(self, autos_adelante, estado_semaforo):
        velocidad_objetivo = self.velocidad_maxima
        
        # 1. IDENTIFICAR LA LÍNEA DE DETENCIÓN
        if self.direccion == 'V': 
            linea_freno = CENTRO_Y - ANCHO_CALLE // 2 - self.alto
        elif self.direccion == 'H': 
            linea_freno = CENTRO_X - ANCHO_CALLE // 2 - self.ancho

        # 2. LEER EL SEMÁFORO (Cualquier cosa que no sea su verde, es rojo)
        esta_en_rojo = False
        
        if self.direccion == 'V':
            if estado_semaforo != 'V_VERDE':
                esta_en_rojo = True
        elif self.direccion == 'H':
            if estado_semaforo != 'H_VERDE':
                esta_en_rojo = True

        # 3. RADAR DE OBSTÁCULOS Y FRENADO FÍSICO
        distancia_mas_cercana = float('inf') 

        if self.direccion == 'V':
            if esta_en_rojo == True and self.y <= linea_freno:
                distancia_al_freno = linea_freno - self.y
                if distancia_al_freno < distancia_mas_cercana:
                    distancia_mas_cercana = distancia_al_freno

            for otro_auto in autos_adelante:
                if self.y < otro_auto.y: 
                    distancia = otro_auto.y - (self.y + self.alto) 
                    if distancia < distancia_mas_cercana:
                        distancia_mas_cercana = distancia 

            if distancia_mas_cercana < (velocidad_objetivo + DISTANCIA_SEGURA):
                velocidad_objetivo = max(0.0, distancia_mas_cercana - DISTANCIA_SEGURA)
                
            self.y += velocidad_objetivo

        elif self.direccion == 'H':
            if esta_en_rojo == True and self.x <= linea_freno:
                distancia_al_freno = linea_freno - self.x
                if distancia_al_freno < distancia_mas_cercana:
                    distancia_mas_cercana = distancia_al_freno

            for otro_auto in autos_adelante:
                if self.x < otro_auto.x:
                    distancia = otro_auto.x - (self.x + self.ancho) 
                    if distancia < distancia_mas_cercana:
                        distancia_mas_cercana = distancia

            if distancia_mas_cercana < (velocidad_objetivo + DISTANCIA_SEGURA):
                velocidad_objetivo = max(0.0, distancia_mas_cercana - DISTANCIA_SEGURA)
                
            self.x += velocidad_objetivo

        # 4. ACTUALIZAR ESTADO DEL VEHÍCULO
        self.velocidad = velocidad_objetivo
        
        if self.velocidad == 0 and esta_en_rojo == True: 
            self.tiempo_espera += 1 / FPS 

        if self.direccion == 'V' and self.y > CENTRO_Y:
            self.cruzo = True
        elif self.direccion == 'H' and self.x > CENTRO_X:
            self.cruzo = True

    def dibujar(self, superficie):
        pygame.draw.rect(superficie, self.color, (int(self.x), int(self.y), self.ancho, self.alto))