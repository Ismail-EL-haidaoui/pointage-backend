"""
HC-SR04 ultrasonic distance sensor wrapper using gpiozero.
Returns 999.0 cm when hardware is absent (safe for testing).
"""
try:
    from gpiozero import DistanceSensor as _DS
    _HW_AVAILABLE = True
except Exception:
    _HW_AVAILABLE = False

from config import TRIG_PIN, ECHO_PIN
from logger import get_logger

log = get_logger("sensor")


class DistanceSensor:
    def __init__(self):
        self._sensor = None
        if _HW_AVAILABLE:
            try:
                self._sensor = _DS(echo=ECHO_PIN, trigger=TRIG_PIN, max_distance=4.0)
                log.info(f"HC-SR04 on TRIG=GPIO{TRIG_PIN} ECHO=GPIO{ECHO_PIN}")
            except Exception as e:
                log.warning(f"Init failed: {e} — distance will always read 999 cm")
        else:
            log.info("gpiozero not available — distance always 999 cm")

    def distance_cm(self) -> float:
        if self._sensor:
            try:
                return self._sensor.distance * 100.0
            except Exception:
                return 999.0
        return 999.0

    def close(self):
        if self._sensor:
            try:
                self._sensor.close()
            except Exception:
                pass
