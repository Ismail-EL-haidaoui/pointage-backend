"""
Scanner — triggered by HC-SR04, captures N frames, votes, publishes identify.
Skips if enrollment is in progress.
"""
import uuid
import time
import threading

try:
    from picamera2 import Picamera2
    _CAM_AVAILABLE = True
except Exception:
    _CAM_AVAILABLE = False

from face_engine import FaceEngine, Gallery
from config import N_PHOTOS, VOTE_THRESHOLD, FACE_THRESHOLD, SCAN_COOLDOWN_S
from logger import get_logger

log = get_logger("scanner")


class Scanner:
    def __init__(self, mqtt_client, lcd):
        self._mqtt      = mqtt_client
        self._lcd       = lcd
        self._eng       = FaceEngine(det_score=0.75)
        self._gal       = None
        self._cam       = None
        self._last_scan = 0.0
        self._gal_lock  = threading.Lock()

        self._load_gallery()
        self._init_camera()

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------
    def _load_gallery(self):
        try:
            with self._gal_lock:
                self._gal = Gallery()
            log.info(f"Gallery loaded — {len(self._gal.labels)} embeddings")
        except Exception as e:
            log.warning(f"Gallery not found: {e}")
            self._gal = None

    def reload_gallery(self):
        """Called from EnrollService after enrollment completes."""
        log.info("Reloading gallery...")
        self._load_gallery()

    def _init_camera(self):
        if not _CAM_AVAILABLE:
            log.info("picamera2 not available — camera disabled")
            return
        try:
            self._cam = Picamera2()
            self._cam.configure(
                self._cam.create_preview_configuration(
                    main={"size": (640, 480), "format": "BGR888"}
                )
            )
            self._cam.start()
            time.sleep(0.5)
            log.info("Camera ready (640x480)")
        except Exception as e:
            log.warning(f"Camera init failed: {e}")
            self._cam = None

    # ------------------------------------------------------------------
    # Scan
    # ------------------------------------------------------------------
    def scan(self, enrolling: bool = False):
        """
        Capture N_PHOTOS frames, vote on identity, publish identify.
        Skips if on cooldown, gallery missing, or enrollment running.
        """
        if enrolling:
            log.debug("Scan skipped — enrollment in progress")
            return

        now = time.time()
        if now - self._last_scan < SCAN_COOLDOWN_S:
            return
        self._last_scan = now

        with self._gal_lock:
            gal = self._gal

        if gal is None:
            log.warning("No gallery — cannot identify")
            self._lcd.show("No gallery", "Enroll first")
            return

        self._lcd.show("Scanning...", "Please wait")
        log.info("Scan started")

        votes           = {}
        best_score      = 0.0
        frames_captured = 0

        for _ in range(N_PHOTOS):
            frame = self._capture_frame()
            if frame is None:
                time.sleep(0.1)
                continue
            frames_captured += 1
            emb = self._eng.embed_largest(frame)
            if emb is None:
                continue
            label, score = gal.identify(emb, FACE_THRESHOLD)
            if label:
                votes[label] = votes.get(label, 0) + 1
                best_score = max(best_score, score)
            time.sleep(0.05)

        req_id = str(uuid.uuid4())[:8]

        if votes:
            winner = max(votes, key=votes.get)
            if votes[winner] >= VOTE_THRESHOLD:
                log.info(f"Identified: {winner}  votes={votes[winner]}/{frames_captured}  score={best_score:.3f}")
                self._mqtt.publish_identify(req_id, winner, best_score)
                return

        log.info(f"Unknown  votes={votes}  frames={frames_captured}")
        self._mqtt.publish_identify(req_id, None, best_score)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _capture_frame(self):
        if self._cam:
            try:
                return self._cam.capture_array()
            except Exception as e:
                log.warning(f"Capture error: {e}")
        return None

    def close(self):
        if self._cam:
            try:
                self._cam.stop()
                log.info("Camera stopped")
            except Exception:
                pass
