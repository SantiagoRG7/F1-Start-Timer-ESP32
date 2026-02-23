# Semáforo F1 con LCD 16x2 (I2C), 10 LEDs (5 rojos + 5 verdes),
# START/STOP/RESET (STOP por IRQ, RESET por IRQ), tiempos:
# R1 inmediato, R2..R5 cada 1 s, GO aleatorio 2–4 s,
# y buzzer PWM con beeps cortos estilo salida de carreras.

from machine import Pin, I2C, PWM
import time
from lcd_api import LcdApi
from i2c_lcd import I2cLcd

# ===================== LCD: I2C en SCL=32, SDA=33 =====================
i2c = I2C(0, scl=Pin(32), sda=Pin(33), freq=400000)
devices = i2c.scan()
lcd = I2cLcd(i2c, devices[0], 2, 16, backlight=True) if devices else None

def print_lcd(line1="", line2=""):
    """Imprime 2 líneas en la LCD (recortadas a 16 chars)."""
    if lcd is None:
        return
    lcd.clear()
    lcd.move_to(0, 0); lcd.putstr(line1[:16] if line1 else "")
    lcd.move_to(0, 1); lcd.putstr(line2[:16] if line2 else "")

# ===================== Pines y tiempos del semáforo =====================
RED_PINS   = [2, 4, 16, 17, 19]   # 5 rojos
GREEN_PINS = [21, 22, 23, 25, 26] # 5 verdes

BTN_START_PIN = 13  # START
BTN_STOP_PIN  = 27  # STOP  (IRQ)
BTN_RESET_PIN = 14  # RESET (IRQ)

RED_STEP_MS         = 1000  # R2..R5 cada 1 s
GO_RANDOM_MIN_MS    = 2000  # GO aleatorio 2 s mínimo
GO_RANDOM_MAX_MS    = 4000  # GO aleatorio 4 s máximo
DEBOUNCE_MS         = 200   # debounce botones
LED_ACTIVE_LOW      = False # wiring: GPIO -> R -> LED -> GND

# ===================== Buzzer PWM =====================
BUZZER_PIN = 18
buzzer = PWM(Pin(BUZZER_PIN), duty=0)

def beep(freq=1000, dur_ms=80, duty=512):
    """Beep corto por PWM."""
    try:
        buzzer.freq(freq)
        buzzer.duty(duty)
        time.sleep_ms(dur_ms)
    finally:
        buzzer.duty(0)

def beep_start():  # Beep al iniciar (START/R1)
    beep(900, 70)

def beep_red():    # Beep por cada rojo (R2..R5)
    beep(900, 70)

def beep_go():     # Beep distinto en GO
    beep(600, 70)
    # time.sleep_ms(40); beep(2300, 80)  # doble beep opcional

# ===================== Utilidades de tiempo / aleatorio =====================
def ms():
    return time.ticks_ms()

def elapsed_ms(t0, t1=None):
    if t1 is None:
        t1 = ms()
    return time.ticks_diff(t1, t0)

try:
    import urandom
    def rand_ms(a, b):
        span = b - a + 1
        r = urandom.getrandbits(16) % span
        return a + r
except:
    def rand_ms(a, b):
        return a

# ===================== LEDs helpers =====================
def make_led(pin_num):
    p = Pin(pin_num, Pin.OUT)
    p.value(1 if LED_ACTIVE_LOW else 0)  # apagado
    return p

def led_on(p):
    p.value(0 if LED_ACTIVE_LOW else 1)

def led_off(p):
    p.value(1 if LED_ACTIVE_LOW else 0)

led_reds   = [make_led(p) for p in RED_PINS]
led_greens = [make_led(p) for p in GREEN_PINS]

def all_reds(state=False):
    for l in led_reds:
        (led_on if state else led_off)(l)

def all_greens(state=False):
    for l in led_greens:
        (led_on if state else led_off)(l)

def all_off():
    all_reds(False); all_greens(False)

# ===================== Botones / IRQ =====================
btn_start = Pin(BTN_START_PIN, Pin.IN, Pin.PULL_UP)
btn_stop  = Pin(BTN_STOP_PIN,  Pin.IN, Pin.PULL_UP)
btn_reset = Pin(BTN_RESET_PIN, Pin.IN, Pin.PULL_UP)

_last_start_ms = 0
_last_stop_ms  = 0
reset_requested = False
_last_reset_irq = 0

# STOP (IRQ): bandera de flanco y sello de tiempo
stop_edge_requested = False
stop_edge_time_ms   = 0

def pressed_once(btn):
    """Sondeo con debounce para START."""
    global _last_start_ms
    now = ms()
    if btn.value() == 0 and elapsed_ms(_last_start_ms, now) > DEBOUNCE_MS:
        while btn.value() == 0:
            time.sleep_ms(5)
        _last_start_ms = now
        return True
    return False

def on_reset_irq(pin):
    """IRQ RESET: pone bandera con debounce (flanco FALLING)."""
    global reset_requested, _last_reset_irq
    now = ms()
    if elapsed_ms(_last_reset_irq, now) > DEBOUNCE_MS:
        _last_reset_irq = now
        reset_requested = True

def on_stop_irq(pin):
    """IRQ STOP: registra flanco y timestamp (para falso/tiempo)."""
    global stop_edge_requested, stop_edge_time_ms, _last_stop_ms
    now = ms()
    if elapsed_ms(_last_stop_ms, now) > DEBOUNCE_MS:
        _last_stop_ms = now
        stop_edge_requested = True
        stop_edge_time_ms   = now

btn_reset.irq(trigger=Pin.IRQ_FALLING, handler=on_reset_irq)
btn_stop.irq(trigger=Pin.IRQ_FALLING, handler=on_stop_irq)

# ===================== Mensajes =====================
def print_intro():
    print("\n=== Semáforo F1 + Buzzer ===")
    print("R1 inmediato (+beep); R2..R5 cada 1 s (+beep); GO aleatorio 2–4 s (+beep distinto).")
    print("STOP antes de GO = Falso (IRQ). STOP en GO = tiempo (IRQ). RESET por IRQ.")
    print_lcd("Sistema listo", "Presione START")

def show_ready():
    print("READY"); print_lcd("READY", "")

def show_set():
    print("SET");   print_lcd("SET", "")

def show_go():
    print("GO");    print_lcd("GO", "Cronometro ON")

def show_false_start():
    print(">>> Salida en Falso")
    print_lcd("Salida en Falso", "Presione RESET")

def show_final_time(sec):
    print("Tiempo total: {:.3f} s".format(sec))
    print_lcd("Tiempo total:", "{:.3f} s".format(sec))

def blink(group_fn, times=3, on_ms=150, off_ms=150):
    """Parpadeo corto de confirmación."""
    for _ in range(times):
        group_fn(False); time.sleep_ms(off_ms)
        group_fn(True);  time.sleep_ms(on_ms)
    group_fn(False)

# ===================== Lógica del juego =====================
def wait_for_reset():
    """Tras falso o tiempo válido, espera RESET; limpia banderas al reiniciar."""
    global reset_requested, stop_edge_requested
    print("Presione RESET para reiniciar...")
    while True:
        if reset_requested:
            reset_requested = False
            stop_edge_requested = False
            return
        time.sleep_ms(20)

def run_trial():
    """Rojos -> espera aleatoria -> GO -> medir STOP."""
    global reset_requested, stop_edge_requested

    # Estado inicial por intento
    stop_edge_requested = False
    all_off()
    print_intro()

    # 1) Espera START (RESET tiene prioridad)
    while True:
        if reset_requested:
            reset_requested = False
            stop_edge_requested = False
            all_off(); print_intro()
        if pressed_once(btn_start):
            break
        time.sleep_ms(10)

    # 2) R1 inmediato + beep; R2..R5 cada 1 s
    show_ready()
    led_on(led_reds[0])     # R1 ON en t=0
    beep_start()
    print("Rojo 1/5 ON (t=0)")
    t_start = ms()

    for idx in range(1, 5):                       # idx=1..4 -> R2..R5
        target = idx * RED_STEP_MS
        while elapsed_ms(t_start) < target:
            if reset_requested:
                reset_requested = False
                stop_edge_requested = False
                all_off(); print_intro(); return
            if stop_edge_requested:                # Falso arranque inmediato
                stop_edge_requested = False
                show_false_start()
                for _ in range(6):
                    all_reds(False); time.sleep_ms(120)
                    all_reds(True);  time.sleep_ms(120)
                all_off(); wait_for_reset(); return
            time.sleep_ms(5)

        led_on(led_reds[idx])                     # Enciende siguiente rojo
        beep_red()
        print("Rojo {}/5 ON (t≈{} ms)".format(idx + 1, target))
        if idx == 3:                              # Al encender R4 -> SET
            show_set()

    # 3) Espera aleatoria 2–4 s antes de GO (también puede ocurrir falso)
    extra_wait = rand_ms(GO_RANDOM_MIN_MS, GO_RANDOM_MAX_MS)
    print("Esperando aleatorio antes de GO: {} ms".format(extra_wait))

    t_wait0 = ms()
    while elapsed_ms(t_wait0) < extra_wait:
        if reset_requested:
            reset_requested = False
            stop_edge_requested = False
            all_off(); print_intro(); return
        if stop_edge_requested:
            stop_edge_requested = False
            show_false_start()
            for _ in range(6):
                all_reds(False); time.sleep_ms(120)
                all_reds(True);  time.sleep_ms(120)
            all_off(); wait_for_reset(); return
        time.sleep_ms(5)

    # 4) GO: rojos OFF, verdes ON, beep distinto, inicia cronómetro
    all_reds(False)
    all_greens(True)
    show_go()
    beep_go()
    t_go = ms()

    # 5) Cronómetro: espera flanco STOP (IRQ) o RESET
    while True:
        if reset_requested:
            reset_requested = False
            stop_edge_requested = False
            all_off(); print_intro(); return
        if stop_edge_requested:
            stop_edge_requested = False
            total_ms = elapsed_ms(t_go, stop_edge_time_ms)
            total_s  = total_ms / 1000.0
            show_final_time(total_s)
            blink(all_greens, times=3)
            all_off(); wait_for_reset(); return
        time.sleep_ms(2)

# ===================== Bucle principal =====================
if __name__ == "__main__":
    while True:
        run_trial()