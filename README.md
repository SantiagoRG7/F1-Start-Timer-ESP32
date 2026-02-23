# F1 Start Timer – ESP32 (MicroPython)

Juego de tiempo de reacción tipo semáforo de carreras:
- Al presionar START, el primer LED rojo (R1) enciende de inmediato con un beep.
- Los rojos R2–R5 se encienden cada 1 segundo.
- Tras R5, hay una espera aleatoria de 2–4 segundos antes de activar GO.
- GO enciende los 5 LEDs verdes y suena un beep distinto.
- STOP antes de GO ⇒ Salida en Falso (detección inmediata por interrupción).
- STOP después de GO ⇒ muestra el tiempo total de reacción.
- RESET por interrupción reinicia en cualquier momento.
- La LCD 16x2 I2C muestra READY/SET/GO, salida en falso y el tiempo final.
- El buzzer emite beeps cortos estilo salida de carreras.

## Pines usados

### LEDs
- Rojos: GPIO 2, 4, 16, 17, 19
- Verdes: GPIO 21, 22, 23, 25, 26

### Botones
- START: GPIO 13 (PULL_UP; botón a GND)
- STOP:  GPIO 27 (IRQ FALLING; botón a GND)
- RESET: GPIO 14 (IRQ FALLING; botón a GND)

### LCD I2C
- SDA: GPIO 33
- SCL: GPIO 32
- VCC: 5V
- GND: GND

### Buzzer
- Señal: GPIO 18 (PWM)
- GND: GND

## Instrucciones para jugar
1. Carga los archivos `main.py`, `lcd_api.py`, `i2c_lcd.py` (y `diagram.json` si usas Wokwi).
2. Presiona START para iniciar la secuencia.
3. STOP durante rojos ⇒ Salida en Falso (usar RESET).
4. STOP durante GO ⇒ muestra el tiempo total.
5. RESET reinicia el juego en cualquier momento.