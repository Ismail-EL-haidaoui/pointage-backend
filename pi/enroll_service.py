"""
Enrollment service — listens for enroll/cmd MQTT message, captures photos,
rebuilds gallery.npz, publishes progress via enroll/status.
Sets self.enrolling = True while running so the main loop pauses scanning.

Also runs a MJPEG HTTP server on STREAM_PORT during enrollment so the
student can see a live preview with face rectangle overlay in the browser.
"""
import time
import threading
import io
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

try:
    from picamera2 import Picamera2
    _CAM_AVAILABLE = True
except Exception:
    _CAM_AVAILABLE = False

import cv2
from face_engine import FaceEngine, Gallery, BASE, MIN_FACE
from config import STREAM_PORT
from logger import get_logger

log = get_logger("enroll")

DATASET_DIR = BASE / "dataset"
IMG_EXT     = {".jpg", ".jpeg", ".png"}
BLUR_MIN    = 8.0


# -----------------------------------------------------------------------
# MJPEG streamer
# -----------------------------------------------------------------------
class _StreamState:
    """Shared state between the capture loop and the HTTP server."""
    def __init__(self):
        self._lock  = threading.Lock()
        self._frame = b""            # latest JPEG bytes

    def put(self, jpeg: bytes):
        with self._lock:
            self._frame = jpeg

    def get(self) -> bytes:
        with self._lock:
            return self._frame


_stream_state = _StreamState()


class _MJPEGHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass   # silence HTTP access logs

    def do_GET(self):
        if self.path == "/stream":
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                while True:
                    frame = _stream_state.get()
                    if frame:
                        self.wfile.write(b"--frame\r\n")
                        self.wfile.write(b"Content-Type: image/jpeg\r\n\r\n")
                        self.wfile.write(frame)
                        self.wfile.write(b"\r\n")
                    time.sleep(0.05)
            except Exception:
                pass
        else:
            self.send_response(404)
            self.end_headers()


class MJPEGStreamer:
    def __init__(self, port: int):
        self._port   = port
        self._server = None
        self._thread = None

    def start(self):
        try:
            self._server = HTTPServer(("0.0.0.0", self._port), _MJPEGHandler)
            self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
            self._thread.start()
            log.info(f"MJPEG stream started on port {self._port}")
        except Exception as e:
            log.warning(f"Could not start MJPEG server: {e}")

    def stop(self):
        if self._server:
            # shutdown() blocks until serve_forever() exits.
            # Run it in a background thread so the enrollment flow is not blocked
            # by an active browser connection holding the stream open.
            server = self._server
            self._server = None
            def _do_stop():
                try:
                    server.shutdown()
                except Exception:
                    pass
            threading.Thread(target=_do_stop, daemon=True).start()
            log.info("MJPEG stream stopped")

    def push(self, frame, faces, captured: int, total: int):
        """Encode frame to JPEG with overlay and push to stream state."""
        try:
            preview = frame.copy()
            for f in faces:
                x, y, w, h = int(f[0]), int(f[1]), int(f[2]), int(f[3])
                color = (0, 255, 0) if len(faces) == 1 else (0, 0, 255)
                cv2.rectangle(preview, (x, y), (x + w, y + h), color, 2)
            label = f"Captured: {captured}/{total}  |  {'OK' if len(faces) == 1 else 'Adjust position'}"
            cv2.putText(preview, label, (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
            _, buf = cv2.imencode(".jpg", preview, [cv2.IMWRITE_JPEG_QUALITY, 70])
            _stream_state.put(buf.tobytes())
        except Exception:
            pass


# -----------------------------------------------------------------------
# Enroll service
# -----------------------------------------------------------------------
class EnrollService:
    def __init__(self, mqtt_client, lcd, on_gallery_updated=None, scanner=None):
        self._mqtt               = mqtt_client
        self._lcd                = lcd
        self._on_gallery_updated = on_gallery_updated
        self._scanner            = scanner
        self._eng                = FaceEngine(det_score=0.75)
        self._lock               = threading.Lock()
        self._streamer           = MJPEGStreamer(STREAM_PORT)
        self.enrolling           = False

        self._mqtt.on_enroll_cmd(self._handle_cmd)
        self._mqtt.on_unenroll_cmd(self._handle_unenroll)

    # ------------------------------------------------------------------
    # MQTT handlers
    # ------------------------------------------------------------------
    def _handle_unenroll(self, payload: dict):
        user_id = str(payload.get("user_id", "")).strip()
        if not user_id:
            log.warning("Unenroll: missing user_id")
            return
        threading.Thread(target=self._run_unenroll, args=(user_id,), daemon=True).start()

    def _run_unenroll(self, user_id: str):
        import shutil
        dataset_dir = DATASET_DIR / user_id
        if dataset_dir.exists():
            shutil.rmtree(dataset_dir)
            log.info(f"Deleted dataset for user={user_id}")
        else:
            log.info(f"No dataset found for user={user_id} - nothing to delete")
        # Rebuild gallery without this user
        try:
            self._rebuild_gallery()
            log.info(f"Gallery rebuilt after unenroll of user={user_id}")
            if self._on_gallery_updated:
                self._on_gallery_updated()
            self._mqtt.publish_gallery_state(self._get_enrolled_ids())
        except ValueError:
            # No users left in gallery - delete gallery.npz
            gallery_file = BASE / "gallery.npz"
            if gallery_file.exists():
                gallery_file.unlink()
            log.info("Gallery cleared - no enrolled users remaining")
            if self._on_gallery_updated:
                self._on_gallery_updated()
            self._mqtt.publish_gallery_state([])
        except Exception as e:
            log.error(f"Gallery rebuild after unenroll failed: {e}")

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
    # Enrollment loop
    # ------------------------------------------------------------------
    def _run_enroll(self, session: str, user_id: str, n_photos: int):
        with self._lock:
            self.enrolling = True

        log.info(f"Starting  session={session}  user={user_id}  n_photos={n_photos}")
        self._lcd.show("Enrolling...", user_id[:16])
        self._mqtt.publish_enroll_status(session, "capturing", embeddings_count=0)

        # Borrow the camera from scanner instead of opening a new instance
        # This avoids the libcamera double-acquire error
        if self._scanner:
            cam = self._scanner.lend_camera()
        else:
            cam = self._open_camera()

        out_dir = DATASET_DIR / user_id
        out_dir.mkdir(parents=True, exist_ok=True)
        captured = 0
        attempts = 0

        # Start MJPEG stream
        self._streamer.start()

        while captured < n_photos and attempts < n_photos * 6:
            attempts += 1
            frame = self._capture(cam)
            if frame is None:
                time.sleep(0.1)
                continue

            faces = self._eng.detect(frame)
            valid = [f for f in faces if f[2] >= MIN_FACE]

            # Push frame to MJPEG stream with overlay
            self._streamer.push(frame, valid, captured, n_photos)

            if len(valid) != 1:
                time.sleep(0.05)
                continue

            cv2.imwrite(str(out_dir / f"{captured:04d}.jpg"), frame)
            captured += 1
            self._lcd.show(f"Cap {captured}/{n_photos}", user_id[:16])
            self._mqtt.publish_enroll_status(session, "capturing", embeddings_count=captured)
            time.sleep(0.1)

        # Stop MJPEG stream
        self._streamer.stop()

        # Return camera to scanner (do not close it)
        if self._scanner:
            self._scanner.return_camera(cam)
        else:
            self._close_camera(cam)

        if captured < n_photos:
            msg = f"only {captured}/{n_photos} frames"
            log.warning(f"Failed: {msg}")
            self._lcd.show("Enroll FAILED", msg[:16])
            self._mqtt.publish_enroll_status(session, "failed", embeddings_count=captured, error=msg)
            self.enrolling = False
            return

        # Publish done immediately so the frontend closes
        self._lcd.show("Enroll OK!", user_id[:16])
        self._mqtt.publish_enroll_status(session, "done", embeddings_count=captured)
        log.info(f"Enrollment complete — user={user_id}")

        # Rebuild gallery — keep enrolling=True to block new enrollments until done
        try:
            log.info(f"Starting gallery rebuild for user={user_id}")
            self._rebuild_gallery()
            log.info("Gallery rebuild complete")
            if self._on_gallery_updated:
                self._on_gallery_updated()
            self._mqtt.publish_gallery_state(self._get_enrolled_ids())
        except Exception as e:
            import traceback
            log.error(f"Gallery rebuild failed: {e}")
            log.error(traceback.format_exc())
        finally:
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
                cam.close()
            except Exception:
                pass