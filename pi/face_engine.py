from pathlib import Path
import cv2
import numpy as np

BASE = Path(__file__).resolve().parent
MODELS = BASE / "models"
MIN_FACE = 80  # minimum face width in pixels


class FaceEngine:
    def __init__(self, det_score=0.8):
        self.det = cv2.FaceDetectorYN.create(
            str(MODELS / "face_detection_yunet_2023mar_int8.onnx"), "", (320, 320), det_score, 0.3, 5000)
        self.rec = cv2.FaceRecognizerSF.create(
            str(MODELS / "face_recognition_sface_2021dec.onnx"), "")

    def detect(self, img):
        h, w = img.shape[:2]
        self.det.setInputSize((w, h))
        _, faces = self.det.detect(img)
        return [] if faces is None else faces

    def embed(self, img, face):
        feat = self.rec.feature(self.rec.alignCrop(img, face))[0]
        return (feat / np.linalg.norm(feat)).astype(np.float32)

    def embed_largest(self, img, single=False):
        """Embedding of the largest face, or None if no valid face."""
        faces = self.detect(img)
        if len(faces) == 0 or (single and len(faces) != 1):
            return None
        face = max(faces, key=lambda f: f[2] * f[3])
        if face[2] < MIN_FACE:
            return None
        return self.embed(img, face)


class Gallery:
    MODEL_NAME = "SFace_2021dec"

    def __init__(self, path=BASE / "gallery.npz"):
        d = np.load(path, allow_pickle=False)
        assert str(d["model"]) == self.MODEL_NAME, "Gallery built with another model: re-enroll"
        self.E = d["embeddings"].astype(np.float32)   # N x 128
        self.labels = d["labels"]                     # N strings

    @staticmethod
    def save(embeddings, labels, path=BASE / "gallery.npz"):
        np.savez(path, embeddings=np.array(embeddings, dtype=np.float32),
                 labels=np.array(labels), model=np.array(Gallery.MODEL_NAME))

    def best(self, q):
        """(best_label, best_score): highest score per person, then the top person."""
        sims = self.E @ q
        best = {}
        for lab, s in zip(self.labels, sims):
            best[lab] = max(best.get(lab, -1.0), float(s))
        lab = max(best, key=best.get)
        return str(lab), best[lab]

    def score_for(self, q, label):
        """Best similarity against one specific person (used in calibration)."""
        return float((self.E[self.labels == label] @ q).max())

    def identify(self, q, threshold):
        lab, s = self.best(q)
        return (lab, s) if s >= threshold else (None, s)
