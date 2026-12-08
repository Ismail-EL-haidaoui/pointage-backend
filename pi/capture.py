import sys
import cv2
from face_engine import FaceEngine, BASE, MIN_FACE

label = sys.argv[1] if len(sys.argv) > 1 else input("Label (e.g. 1000 or 1001_amal): ").strip()
out = BASE / "dataset" / label
out.mkdir(parents=True, exist_ok=True)

existing = len(list(out.glob("*.jpg")))
count = existing

eng = FaceEngine()
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

print(f"Saving to dataset/{label}/  |  SPACE = capture  |  ESC = quit")

while True:
    ret, frame = cap.read()
    if not ret:
        break

    display = frame.copy()
    faces = eng.detect(frame)
    valid = [f for f in faces if f[2] >= MIN_FACE]

    for f in valid:
        x, y, w, h = map(int, f[:4])
        cv2.rectangle(display, (x, y), (x + w, y + h), (0, 255, 0), 2)

    cv2.putText(display, f"faces: {len(valid)}  saved: {count}", (10, 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
    cv2.imshow("capture  [SPACE=save  ESC=quit]", display)

    key = cv2.waitKey(1) & 0xFF
    if key == 27:
        break
    if key == 32:
        if len(valid) != 1:
            print(f"  skipped: need exactly 1 face, got {len(valid)}")
        else:
            path = out / f"{count:04d}.jpg"
            cv2.imwrite(str(path), frame)
            count += 1
            print(f"  saved {path.name}  (total: {count})")

cap.release()
cv2.destroyAllWindows()
print(f"Done. {count - existing} new photos saved to dataset/{label}/")
