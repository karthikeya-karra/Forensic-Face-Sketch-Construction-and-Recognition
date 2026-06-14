import faiss
import pickle
import numpy as np

INDEX_FILE = "face_index.faiss"
META_FILE = "face_index_meta.pkl"

index = None
metadata = []

try:
    index = faiss.read_index(INDEX_FILE)
    with open(META_FILE, "rb") as f:
        metadata = pickle.load(f)
    print("✅ FAISS index loaded")

except Exception as e:
    print("⚠️ FAISS index not loaded:", e)


def search_face(query_embedding, top_k=5):
    if index is None:
        return []

    query = np.array([query_embedding]).astype("float32")
    distances, indices = index.search(query, top_k)

    results = []
    for i, dist in zip(indices[0], distances[0]):
        if i >= len(metadata):
            continue
        person = metadata[i]
        similarity = 1 / (1 + dist)
        results.append({
            "name": person["name"],
            "details": person["details"],
            "image": person["image"],
            "similarity": round(similarity * 100, 2)
        })

    return results