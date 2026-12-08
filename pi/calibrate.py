import json
import cv2
import numpy as np
import matplotlib.pyplot as plt
from face_engine import FaceEngine, Gallery, BASE

IMG_EXT = {".jpg", ".jpeg", ".png"}
TARGET_FAR = 0.01

def images(folder):
    return [p for p in sorted(folder.rglob("*")) if p.suffix.lower() in IMG_EXT]

eng, gal = FaceEngine(), Gallery()
genuine, impostor = [], []

for p in images(BASE / "eval" / "genuine"):
    e = eng.embed_largest(cv2.imread(str(p)))
    if e is not None:
        genuine.append(gal.score_for(e, p.parent.name))   # folder name = true person

for p in images(BASE / "eval" / "impostor"):
    e = eng.embed_largest(cv2.imread(str(p)))
    if e is not None:
        impostor.append(gal.best(e)[1])

genuine, impostor = np.array(genuine), np.array(impostor)
th = np.arange(0.1, 0.8, 0.005)
frr = np.array([(genuine < t).mean() for t in th])
far = np.array([(impostor >= t).mean() for t in th])

i_eer = np.argmin(np.abs(far - frr))
ok = np.where(far <= TARGET_FAR)[0]
chosen = float(th[ok[0]]) if len(ok) else float(th[i_eer])

print(f"genuine={len(genuine)}  impostor={len(impostor)}")
print(f"EER ≈ {(far[i_eer]+frr[i_eer])/2:.3f} at threshold {th[i_eer]:.3f}")
i = int(np.argmin(np.abs(th - chosen)))
print(f"Chosen threshold = {chosen:.3f}  ->  FAR={far[i]:.3%}  FRR={frr[i]:.3%}")

json.dump({"threshold": chosen, "model": Gallery.MODEL_NAME}, open(BASE / "config.json", "w"))

fig, ax = plt.subplots(1, 3, figsize=(15, 4))
ax[0].hist(genuine, 30, alpha=.6, label="genuine"); ax[0].hist(impostor, 30, alpha=.6, label="impostor")
ax[0].axvline(chosen, color="k", ls="--"); ax[0].set_title("Score distributions"); ax[0].legend()
ax[1].plot(th, far, label="FAR"); ax[1].plot(th, frr, label="FRR")
ax[1].axvline(chosen, color="k", ls="--"); ax[1].set_title("FAR / FRR vs threshold"); ax[1].legend()
ax[2].plot(far, 1 - frr); ax[2].set_xlabel("FAR"); ax[2].set_ylabel("TPR"); ax[2].set_title("ROC")
plt.tight_layout(); plt.savefig(BASE / "calibration.png", dpi=150); plt.show()