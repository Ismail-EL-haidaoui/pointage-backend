"""
LCD helper — wraps RPLCD CharLCD (16x2 I2C PCF8574).
Silently skips if LCD hardware is absent (safe for testing).
"""
try:
    from RPLCD.i2c import CharLCD as _CharLCD
    _LCD_AVAILABLE = True
except Exception:
    _LCD_AVAILABLE = False

import threading
from config import LCD_ADDRESS, LCD_PORT, LCD_COLS, LCD_ROWS
from logger import get_logger

log = get_logger("lcd")


class LCD:
    def __init__(self):
        self._lock = threading.Lock()
        self._lcd = None
        if _LCD_AVAILABLE:
            try:
                self._lcd = _CharLCD(
                    i2c_expander="PCF8574",
                    address=LCD_ADDRESS,
                    port=LCD_PORT,
                    cols=LCD_COLS,
                    rows=LCD_ROWS,
                    charmap="A00",
                    auto_linebreaks=False,
                )
                self._lcd.clear()
                log.info(f"Initialized at I2C 0x{LCD_ADDRESS:02X} port={LCD_PORT}")
            except Exception as e:
                log.warning(f"Init failed: {e} — running without LCD")
                self._lcd = None
        else:
            log.info("RPLCD not available — running without LCD")

    def show(self, line1: str, line2: str = ""):
        l1 = line1[:LCD_COLS - 1].ljust(LCD_COLS - 1)
        l2 = line2[:LCD_COLS - 1].ljust(LCD_COLS - 1)
        log.info(f"Display: '{l1.strip()}' | '{l2.strip()}'")
        with self._lock:
            if self._lcd:
                try:
                    self._lcd.clear()
                    self._lcd.cursor_pos = (0, 0)
                    self._lcd.write_string(l1)
                    self._lcd.cursor_pos = (1, 0)
                    self._lcd.write_string(l2)
                except Exception as e:
                    log.warning(f"Write error: {e}")

    def clear(self):
        if self._lcd:
            try:
                self._lcd.clear()
            except Exception:
                pass

    def close(self):
        if self._lcd:
            try:
                self._lcd.clear()
                self._lcd.close(clear=True)
            except Exception:
                pass
