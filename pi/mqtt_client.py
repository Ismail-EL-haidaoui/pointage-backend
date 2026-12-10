"""
MQTT client for the Raspberry Pi.
Connects to the Windows broker and exposes publish/subscribe helpers.
Auto-reconnects on unexpected disconnect.
"""
import json
import threading
import time
import paho.mqtt.client as mqtt

from config import BROKER, PORT, MQTT_USERNAME, MQTT_PASSWORD, DEVICE_ID, KEEPALIVE
from logger import get_logger

log = get_logger("mqtt")

# --- Topic map ---
T_IDENTIFY      = f"pointage/{DEVICE_ID}/identify"
T_DECISION      = f"pointage/{DEVICE_ID}/decision"
T_ENROLL_CMD    = f"pointage/{DEVICE_ID}/enroll/cmd"
T_ENROLL_STATUS = f"pointage/{DEVICE_ID}/enroll/status"
T_GALLERY_STATE = f"pointage/{DEVICE_ID}/gallery/state"
T_UNENROLL      = f"pointage/{DEVICE_ID}/unenroll"
T_STATUS        = f"pointage/{DEVICE_ID}/status"


class PiMQTTClient:
    def __init__(self):
        self._client = mqtt.Client(client_id=f"{DEVICE_ID}_pi")
        self._client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
        self._client.will_set(
            T_STATUS, json.dumps({"status": "offline"}), qos=1, retain=True
        )
        self._client.on_connect    = self._on_connect
        self._client.on_disconnect = self._on_disconnect
        self._client.on_message    = self._on_message

        self._decision_callbacks   = []
        self._enroll_cmd_callbacks = []
        self._unenroll_callbacks   = []
        self._connected            = threading.Event()
        self._running              = False

    # ------------------------------------------------------------------
    # Connection
    # ------------------------------------------------------------------
    def connect(self):
        """Block until broker is reachable, then start network loop."""
        while True:
            try:
                self._client.connect(BROKER, PORT, keepalive=KEEPALIVE)
                break
            except Exception as e:
                log.warning(f"Cannot reach {BROKER}:{PORT} — {e}. Retrying in 5s...")
                time.sleep(5)

        self._running = True
        threading.Thread(target=self._client.loop_forever, daemon=True).start()

        if not self._connected.wait(timeout=15):
            log.warning("Connected flag not set after 15s — broker may be slow")

    def disconnect(self):
        self._running = False
        try:
            self._client.publish(
                T_STATUS, json.dumps({"status": "offline"}), qos=1, retain=True
            )
        except Exception:
            pass
        self._client.disconnect()

    # ------------------------------------------------------------------
    # Callbacks
    # ------------------------------------------------------------------
    def _on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            log.info(f"Connected to {BROKER}:{PORT}")
            client.subscribe(T_DECISION,   qos=1)
            client.subscribe(T_ENROLL_CMD, qos=1)
            client.subscribe(T_UNENROLL,   qos=1)
            client.publish(T_STATUS, json.dumps({"status": "online"}), qos=1, retain=True)
            self._connected.set()
        else:
            log.error(f"Connection refused (rc={rc})")

    def _on_disconnect(self, client, userdata, rc):
        self._connected.clear()
        if rc != 0 and self._running:
            log.warning(f"Unexpected disconnect (rc={rc}) — paho will auto-reconnect")
        else:
            log.info("Disconnected cleanly")

    def _on_message(self, client, userdata, msg):
        try:
            payload = json.loads(msg.payload.decode())
        except Exception:
            payload = {}

        if msg.topic == T_DECISION:
            for cb in self._decision_callbacks:
                try:
                    cb(payload)
                except Exception as e:
                    log.error(f"Decision callback error: {e}")
        elif msg.topic == T_ENROLL_CMD:
            for cb in self._enroll_cmd_callbacks:
                try:
                    cb(payload)
                except Exception as e:
                    log.error(f"Enroll cmd callback error: {e}")
        elif msg.topic == T_UNENROLL:
            for cb in self._unenroll_callbacks:
                try:
                    cb(payload)
                except Exception as e:
                    log.error(f"Unenroll callback error: {e}")

    # ------------------------------------------------------------------
    # Subscribe helpers
    # ------------------------------------------------------------------
    def on_decision(self, callback):
        self._decision_callbacks.append(callback)

    def on_enroll_cmd(self, callback):
        self._enroll_cmd_callbacks.append(callback)

    def on_unenroll_cmd(self, callback):
        self._unenroll_callbacks.append(callback)

    # ------------------------------------------------------------------
    # Publish helpers
    # ------------------------------------------------------------------
    def publish_identify(self, req_id: str, user_id, score: float):
        payload = {"req_id": req_id, "user_id": user_id, "score": round(float(score), 4)}
        self._client.publish(T_IDENTIFY, json.dumps(payload), qos=1)
        log.info(f"→ identify  user={user_id}  score={score:.3f}  req={req_id}")

    def publish_enroll_status(
        self, session: str, state: str, embeddings_count: int = 0, error: str = ""
    ):
        payload = {
            "session": session, "state": state,
            "embeddings_count": embeddings_count, "error": error,
        }
        self._client.publish(T_ENROLL_STATUS, json.dumps(payload), qos=1)
        log.info(f"→ enroll/status  session={session}  state={state}")

    def publish_gallery_state(self, enrolled_ids: list, model_version: str = "SFace_2021dec"):
        payload = {"enrolled_ids": enrolled_ids, "model_version": model_version}
        self._client.publish(T_GALLERY_STATE, json.dumps(payload), qos=1)
        log.info(f"→ gallery/state  ids={enrolled_ids}")
