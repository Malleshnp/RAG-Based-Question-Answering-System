import faiss
import numpy as np
import pickle
import os
from config import settings

class VectorStore:
    def __init__(self, dim: int):
        self.index_path = os.path.join(settings.VECTOR_DB_DIR, "index.faiss")
        self.meta_path = self.index_path + ".meta"

        self.index = faiss.IndexFlatIP(dim)
        self.metadata = []

        if os.path.exists(self.index_path):
            self.load()

    def add(self, embeddings, metadata):
        # Ensure embeddings is 2D (batch_size, embedding_dim)
        if len(embeddings.shape) == 1:
            embeddings = embeddings.reshape(1, -1)
        self.index.add(embeddings.astype("float32"))
        self.metadata.extend(metadata)

    def search(self, query_emb, k, chat_id: str = None):
        scores, ids = self.index.search(
            query_emb.reshape(1, -1).astype("float32"), k
        )
        
        print(f"[DEBUG] VectorStore: Searching for k={k}, total vectors={self.index.ntotal}")
        print(f"[DEBUG] VectorStore: FAISS returned {len(ids[0])} results")

        results = []
        for score, idx in zip(scores[0], ids[0]):
            # Skip invalid indices
            if idx < 0 or idx >= len(self.metadata):
                print(f"[DEBUG] Skipping invalid index: {idx}")
                continue
                
            meta = self.metadata[idx]
            # Optional: still log which chat the result came from
            print(f"[DEBUG] Found: idx={idx}, chat_id={meta.get('chat_id')}, score={score:.4f}")
            results.append((score, meta))

        return results

    def delete_document(self, document_id: str):
        self._rebuild(lambda m: m["document_id"] != document_id)

    def delete_chat(self, chat_id: str):
        self._rebuild(lambda m: m["chat_id"] != chat_id)

    def _rebuild(self, keep_fn):
        kept_vectors = []
        kept_meta = []

        for i, meta in enumerate(self.metadata):
            if keep_fn(meta):
                kept_vectors.append(self.index.reconstruct(i))
                kept_meta.append(meta)

        self.index.reset()
        self.metadata = []

        if kept_vectors:
            self.index.add(np.array(kept_vectors).astype("float32"))
            self.metadata.extend(kept_meta)

    def save(self):
        os.makedirs(os.path.dirname(self.index_path), exist_ok=True)
        faiss.write_index(self.index, self.index_path)
        with open(self.meta_path, "wb") as f:
            pickle.dump(self.metadata, f)

    def load(self):
        self.index = faiss.read_index(self.index_path)
        with open(self.meta_path, "rb") as f:
            self.metadata = pickle.load(f)

_vector_store = None

def get_vector_store(dim: int):
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore(dim)
    return _vector_store
