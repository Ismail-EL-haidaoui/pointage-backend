import cv2
from face_engine import FaceEngine, Gallery, BASE, MIN_FACE

IMG_EXT = {".jpg", ".jpeg", ".png"}
BLUR_MIN = 8.0   # adjust after looking at the printed values

def face_sharpness(img, face):
    x, y, w, h = [max(int(v), 0) for v in face[:4]]
    crop = img[y:y + h, x:x + w]
    if crop.size == 0:
        return 0.0
    crop = cv2.resize(crop, (112, 112))
    return cv2.Laplacian(cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()

eng = FaceEngine()
embeddings, labels = [], []

for person in sorted((BASE / "dataset").iterdir()):
    if not person.is_dir():
        continue
    ok = 0
    for p in sorted(person.iterdir()):
        if p.suffix.lower() not in IMG_EXT:
            continue
        img = cv2.imread(str(p))
        if img is None:
            continue
        faces = eng.detect(img)
        if len(faces) != 1 or faces[0][2] < MIN_FACE:
            print(f"  rejected: {p.name} (faces={len(faces)} or face too small)")
            continue
        sharp = face_sharpness(img, faces[0])
        if sharp < BLUR_MIN:
            print(f"  rejected: {p.name} (sharpness={sharp:.1f})")
            continue
        embeddings.append(eng.embed(img, faces[0]))
        labels.append(person.name)
        ok += 1
        print(f"  ok: {p.name} (sharpness={sharp:.1f})")
    print(f"{person.name}: {ok} valid photos")

if not labels:
    raise SystemExit("No valid photo found: gallery NOT saved.")

Gallery.save(embeddings, labels)
print(f"gallery.npz saved: {len(labels)} embeddings")