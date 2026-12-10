import json
import threading
import paho.mqtt.client as mqtt
from app.core.config import settings


class MQTTClient:
    def __init__(self):
        self.client = mqtt.Client(client_id="server_bridge")
        self._message_handler = None

    def set_message_handler(self, handler):
        self._message_handler = handler

    def setup(self):
        if settings.MQTT_USERNAME:
            self.client.username_pw_set(settings.MQTT_USERNAME, settings.MQTT_PASSWORD)
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        self.client.on_disconnect = self._on_disconnect

    def _on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            print("[MQTT] Connected to broker")
            device = settings.MQTT_DEVICE_ID
            client.subscribe(f"pointage/{device}/identify", qos=1)
            client.subscribe(f"pointage/{device}/enroll/status", qos=1)
            client.subscribe(f"pointage/{device}/gallery/state", qos=1)
            client.subscribe(f"pointage/{device}/status", qos=1)
        else:
            print(f"[MQTT] Connection failed with code {rc}")

    def _on_message(self, client, userdata, msg):
        if self._message_handler:
            self._message_handler(msg.topic, msg.payload)

    def _on_disconnect(self, client, userdata, rc):
        print(f"[MQTT] Disconnected (rc={rc})")

    def connect_async(self):
        self.setup()
        try:
            self.client.connect(settings.MQTT_BROKER, settings.MQTT_PORT, keepalive=60)
            thread = threading.Thread(target=self.client.loop_forever, daemon=True)
            thread.start()
            print(f"[MQTT] Started background loop, connecting to {settings.MQTT_BROKER}:{settings.MQTT_PORT}")
        except Exception as e:
            print(f"[MQTT] WARNING: Could not connect to broker at {settings.MQTT_BROKER}:{settings.MQTT_PORT} — {e}")
            print("[MQTT] Server will start without MQTT. Connect the broker when ready.")

    def publish_decision(self, req_id: str, decision: str, name: str, category: str):
        device = settings.MQTT_DEVICE_ID
        payload = json.dumps(
            {"req_id": req_id, "decision": decision, "name": name, "category": category}
        )
        self.client.publish(f"pointage/{device}/decision", payload, qos=1)

    def publish_unenroll(self, user_id: str):
        device = settings.MQTT_DEVICE_ID
        payload = json.dumps({"user_id": user_id})
        self.client.publish(f"pointage/{device}/unenroll", payload, qos=1)

    def publish_enroll_command(self, session: str, user_id: str, n_photos: int = 15):
        device = settings.MQTT_DEVICE_ID
        payload = json.dumps({"session": session, "user_id": user_id, "n_photos": n_photos})
        self.client.publish(f"pointage/{device}/enroll/cmd", payload, qos=1)

    def disconnect(self):
        self.client.disconnect()


mqtt_client = MQTTClient()
