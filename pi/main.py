"""
Pointage Pi — main entry point.

State machine:
  IDLE      → waiting for person (HC-SR04 <= DETECT_DISTANCE_CM)
  SCANNING  → capturing frames, voting, publishing identify
  WAITING   → waiting for server decision (DECISION_TIMEOUT_S)
  DISPLAY   → showing result on LCD for LCD_DISPLAY_S seconds
  ENROLLING → enrollment running (sensor loop paused)
"""
import signal
import time
import threading

from config import DETECT_DISTANCE_CM, LCD_DISPLAY_S, DECISION_TIMEOUT_S
from lcd import LCD
from sensor import DistanceSensor
from mqtt_client import PiMQTTClient
from scanner import Scanner
from enroll_service import EnrollService
from logger import get_logger

log = get_logger("main")

# ------------------------------------------------------------------
# State machine
# ------------------------------------------------------------------
STATE_IDLE      = "IDLE"
STATE_SCANNING  = "SCANNING"
STATE_WAITING   = "WAITING"
STATE_DISPLAY   = "DISPLAY"

_state      = STATE_IDLE
_state_lock = threading.Lock()


def set_state(s: str):
    global _state
    with _state_lock:
        _state = s
    log.info(f"State → {s}")


def get_state() -> str:
    with _state_lock:
        return _state


# ------------------------------------------------------------------
# Decision handling
# ------------------------------------------------------------------
_decision_ev   = threading.Event()
_last_decision: dict = {}


def _on_decision(payload: dict):
    global _last_decision
    _last_decision = payload
    _decision_ev.set()


def _display_decision(lcd: LCD, payload: dict):
    decision = payload.get("decision", "unknown")
    name     = payload.get("name", "Unknown")
    category = payload.get("category", "")

    if decision == "authorized":
        lcd.show(">> AUTHORIZED <<", name[:15])
        log.info(f"AUTHORIZED — {name} ({category})")
    elif decision == "forbidden":
        lcd.show("!! FORBIDDEN !!", name[:15])
        log.info(f"FORBIDDEN — {name} ({category})")
    else:
        lcd.show("?? UNKNOWN ??", "Not registered")
        log.info("UNKNOWN — not registered")


# ------------------------------------------------------------------
# Main
# ------------------------------------------------------------------
def main():
    log.info("Pointage Pi starting...")

    lcd    = LCD()
    sensor = DistanceSensor()
    mqtt   = PiMQTTClient()

    lcd.show("Connecting...", "MQTT broker")
    mqtt.connect()
    lcd.show("System Ready", "Approach camera")

    scanner = Scanner(mqtt, lcd)
    enroll  = EnrollService(mqtt, lcd, on_gallery_updated=scanner.reload_gallery, scanner=scanner)

    mqtt.on_decision(_on_decision)

    # Publish current gallery on startup so backend knows what's enrolled
    try:
        from face_engine import Gallery
        ids = list(set(str(l) for l in Gallery().labels))
        mqtt.publish_gallery_state(ids)
        log.info(f"Startup gallery state: {ids}")
    except Exception as e:
        log.warning(f"Could not publish gallery state on startup: {e}")

    # ------------------------------------------------------------------
    # Graceful shutdown
    # ------------------------------------------------------------------
    def _shutdown(sig, frame):
        log.info("Shutting down...")
        lcd.show("Shutting down", "")
        scanner.close()
        sensor.close()
        mqtt.disconnect()
        lcd.close()
        raise SystemExit(0)

    signal.signal(signal.SIGINT,  _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------
    log.info("Entering main loop")

    while True:
        current = get_state()

        # ---- IDLE ----
        if current == STATE_IDLE:
            if enroll.enrolling:
                # Enrollment in progress — stay silent, enroll service owns the LCD
                time.sleep(0.2)
                continue

            dist = sensor.distance_cm()
            if dist <= DETECT_DISTANCE_CM:
                log.info(f"Person detected at {dist:.1f} cm")
                set_state(STATE_SCANNING)

        # ---- SCANNING ----
        elif current == STATE_SCANNING:
            _decision_ev.clear()
            scanner.scan(enrolling=enroll.enrolling)
            set_state(STATE_WAITING)

        # ---- WAITING ----
        elif current == STATE_WAITING:
            arrived = _decision_ev.wait(timeout=DECISION_TIMEOUT_S)
            if arrived:
                _display_decision(lcd, _last_decision)
            else:
                log.warning("Decision timeout — no response from server")
                lcd.show("No response", "Server timeout")
            set_state(STATE_DISPLAY)

        # ---- DISPLAY ----
        elif current == STATE_DISPLAY:
            time.sleep(LCD_DISPLAY_S)
            lcd.show("System Ready", "Approach camera")
            set_state(STATE_IDLE)

        time.sleep(0.05)


if __name__ == "__main__":
    main()
