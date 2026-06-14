import faiss
import numpy as np
from app import app
from models import db, Person
from utils import deserialize_encoding
import pickle

INDEX_FILE = "face_index.faiss"
META_FILE = "face_index_meta.pkl"

def build_index():

    with app.app_context():

        persons = Person.query.all()

        embeddings = []
        metadata = []

        for p in persons:

            enc = deserialize_encoding(p.face_encoding)

            embeddings.append(enc)
            metadata.append({
                "id": p.id,
                "name": p.name,
                "details": p.person_details,
                "image": p.image_path
            })

        embeddings = np.array(embeddings).astype("float32")

        dim = embeddings.shape[1]

        index = faiss.IndexFlatL2(dim)

        index.add(embeddings)

        faiss.write_index(index, INDEX_FILE)

        with open(META_FILE, "wb") as f:
            pickle.dump(metadata, f)

        print("Face index built:", len(metadata))

if __name__ == "__main__":
    build_index()