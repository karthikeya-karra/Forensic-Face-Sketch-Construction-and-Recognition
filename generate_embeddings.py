import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

import os
import torch
import numpy as np
import cv2
from insightface.app import FaceAnalysis

# Initialize ArcFace
app = FaceAnalysis(name='buffalo_l')
app.prepare(ctx_id=0)  # use -1 if no GPU

dataset_dir = "dataset"

photo_embeddings = []
sketch_embeddings = []

def get_embedding(image_path):
    img = cv2.imread(image_path)
    if img is None:
        return None

    faces = app.get(img)

    if len(faces) == 0:
        return None

    return faces[0].embedding

# Loop through dataset
for person in os.listdir(dataset_dir):
    person_path = os.path.join(dataset_dir, person)

    photo_path = os.path.join(person_path, "photo.jpg")
    sketch_path = os.path.join(person_path, "sketch.jpg")

    if not os.path.exists(photo_path) or not os.path.exists(sketch_path):
        continue

    photo_emb = get_embedding(photo_path)
    sketch_emb = get_embedding(sketch_path)

    if photo_emb is not None and sketch_emb is not None:
        photo_embeddings.append(photo_emb)
        sketch_embeddings.append(sketch_emb)
    else:
        print(f"⚠️ Skipped: {person}")

# Convert to tensors
photo_embeddings = torch.tensor(np.array(photo_embeddings), dtype=torch.float32)
sketch_embeddings = torch.tensor(np.array(sketch_embeddings), dtype=torch.float32)

# Save
torch.save(photo_embeddings, "photo_embeddings.pt")
torch.save(sketch_embeddings, "sketch_embeddings.pt")

print("✅ Embeddings generated")
print("Photo shape:", photo_embeddings.shape)
print("Sketch shape:", sketch_embeddings.shape)