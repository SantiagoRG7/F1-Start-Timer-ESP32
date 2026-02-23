# i2c_lcd.py
# Adaptador I2C para LCD1602 con expansor PCF8574.
# Requiere: from lcd_api import LcdApi

from lcd_api import LcdApi
import time

class I2cLcd(LcdApi):
    MASK_RS = 0x01
    MASK_RW = 0x02
    MASK_E  = 0x04
    MASK_BL = 0x08

    def __init__(self, i2c, i2c_addr, num_lines, num_columns, backlight=True):
        self.i2c = i2c
        self.i2c_addr = i2c_addr
        self.backlight = self.MASK_BL if backlight else 0x00
        super().__init__(num_lines, num_columns)
        self._init_lcd()

    def _i2c_write(self, data):
        self.i2c.writeto(self.i2c_addr, bytes([data | self.backlight]))

    def _strobe(self, data):
        self._i2c_write(data | self.MASK_E)
        time.sleep_us(500)
        self._i2c_write(data & ~self.MASK_E)
        time.sleep_us(100)

    def _write4bits(self, data):
        self._i2c_write(data)
        self._strobe(data)

    def hal_write_command(self, cmd):
        # Envía un comando en modo 4 bits (alto nibble, bajo nibble).
        self._write4bits((cmd & 0xF0))
        self._write4bits(((cmd << 4) & 0xF0))

    def hal_write_data(self, data):
        # Envía un dato (carácter) en modo 4 bits.
        self._write4bits((data & 0xF0) | self.MASK_RS)
        self._write4bits(((data << 4) & 0xF0) | self.MASK_RS)

    def _init_lcd(self):
        # Secuencia estándar de inicialización HD44780 (4 bits, 2 líneas, ON).
        time.sleep_ms(20)
        self._write4bits(0x30); time.sleep_ms(5)
        self._write4bits(0x30); time.sleep_us(150)
        self._write4bits(0x30)
        self._write4bits(0x20)  # 4-bit mode
        self.hal_write_command(self.LCD_FUNCTION | self.LCD_FUNCTION_2LINES)
        self.hal_write_command(self.LCD_ON_CTRL | self.LCD_ON_DISPLAY)
        self.clear()
        self.hal_write_command(self.LCD_ENTRY_MODE | self.LCD_ENTRY_INC)