# lcd_api.py
# API mínima para displays LCD HD44780 (modo 4 bits).
# Se usa como base por el adaptador I2C (PCF8574).

import time

class LcdApi:
    LCD_CLR             = 0x01
    LCD_HOME            = 0x02
    LCD_ENTRY_MODE      = 0x04
    LCD_ENTRY_INC       = 0x02
    LCD_ENTRY_SHIFT     = 0x01
    LCD_ON_CTRL         = 0x08
    LCD_ON_DISPLAY      = 0x04
    LCD_ON_CURSOR       = 0x02
    LCD_ON_BLINK        = 0x01
    LCD_MOVE            = 0x10
    LCD_MOVE_DISP       = 0x08
    LCD_MOVE_RIGHT      = 0x04
    LCD_FUNCTION        = 0x20
    LCD_FUNCTION_2LINES = 0x08
    LCD_FUNCTION_5x10   = 0x04
    LCD_SET_CGRAM_ADDR  = 0x40
    LCD_SET_DDRAM_ADDR  = 0x80

    def __init__(self, num_lines, num_columns):
        self.num_lines = num_lines
        self.num_columns = num_columns
        self.cursor_x = 0
        self.cursor_y = 0

    def clear(self):
        self.hal_write_command(self.LCD_CLR)
        time.sleep_ms(2)
        self.move_to(0, 0)

    def move_to(self, col, row):
        self.cursor_x = col
        self.cursor_y = row
        addr = col + (0x40 * row)
        self.hal_write_command(self.LCD_SET_DDRAM_ADDR | addr)

    def putstr(self, string):
        # Escribe texto; salta de línea con '\n' y avanza el cursor.
        for ch in string:
            if ch == '\n':
                self.cursor_y = (self.cursor_y + 1) % self.num_lines
                self.move_to(0, self.cursor_y)
            else:
                self.hal_write_data(ord(ch))
                self.cursor_x += 1
                if self.cursor_x >= self.num_columns:
                    self.cursor_x = 0
                    self.cursor_y = (self.cursor_y + 1) % self.num_lines
                    self.move_to(self.cursor_x, self.cursor_y)

    # Las subclases deben implementar:
    # - hal_write_command(self, cmd)
    # - hal_write_data(self, data)