import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

import numpy as np
import cv2
import torch
import torch.nn.functional as F
from insightface.app import FaceAnalysis
from models import Person, db
from projector import SketchProjector


# ----------------------------------------------------
# LOAD ARCFACE MODEL (ONCE)
# ----------------------------------------------------
face_app = FaceAnalysis(name="buffalo_l")
face_app.prepare(ctx_id=-1)  # CPU


# ----------------------------------------------------
# LOAD PROJECTOR (SAFE LOAD)
# ----------------------------------------------------
projector = None

try:
    projector = SketchProjector()
    projector.load_state_dict(torch.load("projector.pth", map_location="cpu"))
    projector.eval()
    print("✅ Projector loaded successfully")

except Exception as e:
    print("⚠️ Projector not loaded:", e)
    projector = None


# ----------------------------------------------------
# APPLY PROJECTION (FOR BOTH SKETCH AND PHOTO)
# ----------------------------------------------------
def apply_projection(embedding):
    """
    Projects any embedding (sketch or photo) into the shared space.
    Used on BOTH sides so cosine similarity is meaningful.
    """
    if projector is None or embedding is None:
        return embedding

    try:
        emb_tensor = torch.tensor(embedding, dtype=torch.float32).unsqueeze(0)

        with torch.no_grad():
            projected = projector(emb_tensor)

        projected = F.normalize(projected, dim=1)
        return projected.squeeze(0).cpu().numpy()

    except Exception as e:
        print("Projection error:", e)
        return embedding


# ----------------------------------------------------
# SKETCH ENHANCEMENT
# ----------------------------------------------------
def enhance_sketch_for_recognition(image_path):
    img = cv2.imread(image_path)

    if img is None:
        return None

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    smooth = cv2.bilateralFilter(gray, 9, 75, 75)
    enhanced = cv2.equalizeHist(smooth)
    enhanced = cv2.cvtColor(enhanced, cv2.COLOR_GRAY2BGR)

    return enhanced


# ----------------------------------------------------
# PHOTO → SKETCH
# ----------------------------------------------------
def convert_to_sketch(image_path, output_path):
    try:
        img = cv2.imread(image_path)

        if img is None:
            return False

        gray_img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        inverted_gray = 255 - gray_img
        blurred = cv2.GaussianBlur(inverted_gray, (111, 111), 0)
        inverted_blur = 255 - blurred
        sketch = cv2.divide(gray_img, inverted_blur, scale=256.0)

        cv2.imwrite(output_path, sketch)
        return True

    except Exception as e:
        print(f"Sketch conversion error: {e}")
        return False


def convert_to_sketch_in_memory(image_bytes):
    try:
        nparr = np.frombuffer(image_bytes, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        inverted_gray = 255 - gray
        blurred = cv2.GaussianBlur(inverted_gray, (121, 121), 0)
        inverted_blur = 255 - blurred
        sketch = cv2.divide(gray, inverted_blur, scale=256.0)

        success, buffer = cv2.imencode(".jpg", sketch)

        if success:
            return buffer.tobytes()

        return None

    except Exception as e:
        print("Sketch memory conversion error:", e)
        return None


# ----------------------------------------------------
# FACE EMBEDDING (ARCFACE)
# ----------------------------------------------------
def get_face_encoding(image_path):
    try:
        img = cv2.imread(image_path)

        if img is None:
            return None

        faces = face_app.get(img)

        if len(faces) == 0:
            return None

        return faces[0].embedding.astype(np.float32)

    except Exception as e:
        print("ArcFace error:", e)
        return None


# ----------------------------------------------------
# SERIALIZATION
# ----------------------------------------------------
def serialize_encoding(encoding):
    return ",".join(map(str, encoding))


def deserialize_encoding(encoding_str):
    return np.array(encoding_str.split(","), dtype=np.float32)


# ----------------------------------------------------
# COSINE SIMILARITY
# ----------------------------------------------------
def cosine_similarity(a, b):
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))


# ----------------------------------------------------
# MATCH SEARCH
# Both sketch AND database encodings are projected
# so they exist in the same space for fair comparison
# ----------------------------------------------------
def find_matches(sketch_encoding, threshold=25):

    persons = Person.query.all()

    if not persons:
        print("[DEBUG] No persons in database")
        return None

    # Project the sketch encoding into shared space
    projected_sketch = apply_projection(sketch_encoding)

    best_person = None
    best_similarity = 0

    for person in persons:
        # Deserialize the raw ArcFace encoding from DB
        known_encoding = deserialize_encoding(person.face_encoding)

        # Project the DB encoding into the SAME shared space
        projected_known = apply_projection(known_encoding)

        # Now both are in the same space — similarity is meaningful
        similarity = cosine_similarity(projected_sketch, projected_known)
        similarity_percent = similarity * 100

        print(f"[DEBUG] {person.name} → {round(similarity_percent, 2)}%")

        if similarity_percent > best_similarity:
            best_similarity = similarity_percent
            best_person = person

    print(f"[DEBUG] Best: {best_person.name if best_person else 'None'} → {round(best_similarity, 2)}%")

    if best_person and best_similarity >= threshold:
        return {
            "person": best_person,
            "similarity": round(best_similarity, 2)
        }

    return None