"""
Enrollment service — listens for enroll/cmd MQTT message, captures photos,
rebuilds gallery.npz, publishes progress via enroll/status.
Sets self.enrolling = True while running so the main loop pauses scanning.
"""
import time
import threading
from pathlib import Path

try:
    from picamera2 import Picamera2
    _CAM_AVAILABLE = True
except Exception:
    _CAM_AVAILABLE = False

import cv2
from face_engine import FaceEngine, Gallery, BASE, MIN_FACE
from logger import get_logger

log = get_logger("enroll")

DATASET_DIR = BASE / "dataset"
IMG_EXT     = {".jpg", ".jpeg", ".png"}
BLUR_MIN    = 8.0


class EnrollService:
    def __init__(self, mqtt_client, lcd, on_gallery_updated=None, scanner=None):
        self._mqtt               = mqtt_client
        self._lcd                = lcd
        self._on_gallery_updated = on_gallery_updated
        self._scanner            = scanner   # to close/reopen camera around enrollment
        self._eng                = FaceEngine(det_score=0.75)
        self._lock               = threading.Lock()
        self.enrolling           = False   # read by main loop

        self._mqtt.on_enroll_cmd(self._handle_cmd)

    # ------------------------------------------------------------------
    # MQTT handler (runs on MQTT thread — must not block)
    # ------------------------------------------------------------------
    def _handle_cmd(self, payload: dict):
        session  = payload.get("session", "unknown")
        user_id  = str(payload.get("user_id", "")).strip()
        n_photos = int(payload.get("n_photos", 15))

        if not user_id:
            self._mqtt.publish_enroll_status(session, "failed", error="missing user_id")
            return
        if self.enrolling:
            self._mqtt.publish_enroll_status(session, "failed", error="already_running")
            return

        threading.Thread(
            target=self._run_enroll,
            args=(session, user_id, n_photos),
            daemon=True,
        ).start()

    # ------------------------------------------------------------------
    # Enrollment loop (background thread)
    # ------------------------------------------------------------------
    def _run_enroll(self, session: str, user_id: str, n_photos: int):
        with self._lock:
            self.enrolling = True

        log.info(f"Starting  session={session}  user={user_id}  n_photos={n_photos}")
        self._lcd.show("Enrolling...", user_id[:16])
        self._mqtt.publish_enroll_status(session, "capturing", embeddings_count=0)

        # Close scanner camera so enrollment can open it
        if self._scanner:
            self._scanner.close()
            time.sleep(0.5)

        out_dir = DATASET_DIR / user_id
        out_dir.mkdir(parents=True, exist_ok=True)

        cam      = self._open_camera()
        captured = 0
        attempts = 0

        # Check if display is available for live preview
        _display = False
        try:
            import os
            if os.environ.get("DISPLAY") or os.path.exists("/tmp/.X11-unix"):
                _display = True
        except Exception:
            pass

        while captured < n_photos and attempts < n_photos * 6:
            attempts += 1
            frame = self._capture(cam)
            if frame is None:
                time.sleep(0.1)
                continue

            faces = self._eng.detect(frame)
            valid = [f for f in faces if f[2] >= MIN_FACE]

            # --- Live preview with face rectangle ---
            if _display:
                try:
                    preview = frame.copy()
                    for f in valid:
                        x, y, w, h = int(f[0]), int(f[1]), int(f[2]), int(f[3])
                        color = (0, 255, 0) if len(valid) == 1 else (0, 0, 255)
                        cv2.rectangle(preview, (x, y), (x + w, y + h), color, 2)
                    label = f"Captured: {captured}/{n_photos}  |  Face: {'OK' if len(valid)==1 else 'Adjust'}"
                    cv2.putText(preview, label, (10, 30),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
                    cv2.imshow("Enrollment — Look at the camera", preview)
                    cv2.waitKey(1)
                except Exception:
                    _display = False

            if len(valid) != 1:
                time.sleep(0.05)
                continue

            cv2.imwrite(str(out_dir / f"{captured:04d}.jpg"), frame)
            captured += 1
            self._lcd.show(f"Cap {captured}/{n_photos}", user_id[:16])
            self._mqtt.publish_enroll_status(session, "capturing", embeddings_count=captured)
            time.sleep(0.1)

        # Close preview window
        if _display:
            try:
                cv2.destroyAllWindows()
            except Exception:
                pass

        self._close_camera(cam)

        if captured < n_photos:
            msg = f"only {captured}/{n_photos} frames"
            log.warning(f"Failed: {msg}")
            self._lcd.show("Enroll FAILED", msg[:16])
            self._mqtt.publish_enroll_status(session, "failed", embeddings_count=captured, error=msg)
            self.enrolling = False
            return

        try:
            self._rebuild_gallery()
            self._lcd.show("Enroll OK!", user_id[:16])
            self._mqtt.publish_enroll_status(session, "done", embeddings_count=captured)
            if self._on_gallery_updated:
                self._on_gallery_updated()
            self._mqtt.publish_gallery_state(self._get_enrolled_ids())
            log.info(f"Enrollment complete — user={user_id}")
        except Exception as e:
            log.error(f"Gallery rebuild failed: {e}")
            self._lcd.show("Gallery error", str(e)[:16])
            self._mqtt.publish_enroll_status(session, "failed", embeddings_count=captured, error=str(e))

        # Reopen scanner camera after enrollment
        if self._scanner:
            self._scanner._init_camera()

        self.enrolling = False

    # ------------------------------------------------------------------
    # Gallery rebuild
    # ------------------------------------------------------------------
    def _rebuild_gallery(self):
        embeddings, labels = [], []
        for person in sorted(DATASET_DIR.iterdir()):
            if not person.is_dir():
                continue
            count = 0
            for p in sorted(person.iterdir()):
                if p.suffix.lower() not in IMG_EXT:
                    continue
                img = cv2.imread(str(p))
                if img is None:
                    continue
                faces = self._eng.detect(img)
                if len(faces) != 1 or faces[0][2] < MIN_FACE:
                    continue
                x, y, w, h = [max(int(v), 0) for v in faces[0][:4]]
                crop = img[y:y + h, x:x + w]
                if crop.size == 0:
                    continue
                crop_r = cv2.resize(crop, (112, 112))
                sharp = cv2.Laplacian(
                    cv2.cvtColor(crop_r, cv2.COLOR_BGR2GRAY), cv2.CV_64F
                ).var()
                if sharp < BLUR_MIN:
                    continue
                embeddings.append(self._eng.embed(img, faces[0]))
                labels.append(person.name)
                count += 1
            if count:
                log.info(f"  {person.name}: {count} valid photos")

        if not labels:
            raise ValueError("No valid photos found in dataset")

        Gallery.save(embeddings, labels)
        log.info(f"Gallery saved — {len(labels)} embeddings, {len(set(labels))} people")

    def _get_enrolled_ids(self) -> list:
        try:
            return list(set(str(l) for l in Gallery().labels))
        except Exception:
            return []

    # ------------------------------------------------------------------
    # Camera helpers
    # ------------------------------------------------------------------
    def _open_camera(self):
        if not _CAM_AVAILABLE:
            return None
        # Close scanner camera first if it exists to avoid conflict
        try:
            from scanner import Scanner  # avoid circular at module level
        except Exception:
            pass
        try:
            cam = Picamera2()
            cam.configure(cam.create_preview_configuration(
                main={"size": (640, 480), "format": "BGR888"}
            ))
            cam.start()
            time.sleep(0.5)
            return cam
        except Exception as e:
            log.warning(f"Camera open failed: {e}")
            return None

    def _capture(self, cam):
        if cam:
            try:
                return cam.capture_array()
            except Exception:
                pass
        return None

    def _close_camera(self, cam):
        if cam:
            try:
                cam.stop()
            except Exception:
                pass
