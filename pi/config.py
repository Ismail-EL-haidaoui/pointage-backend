"""
Pi configuration — loads everything from .env in the same folder.
Never hardcode values here; edit .env instead.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from the same directory as this file
_ENV_FILE = Path(__file__).resolve().parent / ".env"
load_dotenv(_ENV_FILE)

def _get(key: str, default: str) -> str:
    return os.environ.get(key, default)

# --- MQTT ---
BROKER        = _get("BROKER_IP",       "192.168.137.1")
PORT          = int(_get("BROKER_PORT", "1883"))
MQTT_USERNAME = _get("MQTT_USERNAME",   "pi01")
MQTT_PASSWORD = _get("MQTT_PASSWORD",   "pi2005")
DEVICE_ID     = _get("DEVICE_ID",       "pi01")
KEEPALIVE     = int(_get("KEEPALIVE",   "60"))

# --- GPIO (BCM) ---
TRIG_PIN = int(_get("TRIG_PIN", "23"))
ECHO_PIN = int(_get("ECHO_PIN", "24"))

# --- HC-SR04 ---
DETECT_DISTANCE_CM = float(_get("DETECT_DISTANCE_CM", "150"))

# --- Face recognition ---
N_PHOTOS       = int(_get("N_PHOTOS",       "5"))
VOTE_THRESHOLD = int(_get("VOTE_THRESHOLD", "3"))
FACE_THRESHOLD = float(_get("FACE_THRESHOLD", "0.36"))

# --- LCD I2C ---
LCD_ADDRESS = int(_get("LCD_ADDRESS", "0x27"), 16)
LCD_PORT    = int(_get("LCD_PORT",    "1"))
LCD_COLS    = int(_get("LCD_COLS",    "16"))
LCD_ROWS    = int(_get("LCD_ROWS",    "2"))

# --- Timing ---
SCAN_COOLDOWN_S    = float(_get("SCAN_COOLDOWN_S",    "3.0"))
LCD_DISPLAY_S      = float(_get("LCD_DISPLAY_S",      "4.0"))
DECISION_TIMEOUT_S = float(_get("DECISION_TIMEOUT_S", "10.0"))

# --- MJPEG stream ---
STREAM_PORT = int(_get("STREAM_PORT", "8080"))

# --- Logging ---
LOG_LEVEL = _get("LOG_LEVEL", "INFO")
