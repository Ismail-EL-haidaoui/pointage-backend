import json
import time
import cv2
from face_engine import FaceEngine, Gallery, BASE

eng, gal = FaceEngine(), Gallery()
thr = json.load(open(BASE / "config.json"))["threshold"] if (BASE / "config.json").exists() else 0.363

# --- PC / USB webcam ---
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640); cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
read = lambda: cap.read()[1]

# --- Raspberry Pi Camera (uncomment on the Pi, comment the USB block above) ---
# from picamera2 import Picamera2
# cam = Picamera2()
# cam.configure(cam.create_preview_configuration(main={"size": (640, 480), "format": "BGR888"}))
# cam.start()
# read = cam.capture_array

while True:
    frame = read()
    if frame is None:
        break
    t0 = time.time()
    for face in eng.detect(frame):
        x, y, w, h = map(int, face[:4])
        label, score = gal.identify(eng.embed(frame, face), thr)
        color = (0, 200, 0) if label else (0, 0, 255)
        cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
        cv2.putText(frame, f"{label or 'unknown'} {score:.2f}", (x, y - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
    cv2.putText(frame, f"{(time.time()-t0)*1000:.0f} ms", (10, 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
    cv2.imshow("test", frame)
    if (cv2.waitKey(1) & 0xFF) == 27:   # Esc
        break
cap.release()
cv2.destroyAllWindows()