from .embedding_service import get_embedding_service
from .vector_store import get_vector_store
from config import settings

class Retriever:
    def __init__(self):
        self.embedder = get_embedding_service()
        self.store = get_vector_store(self.embedder.dim())

    def retrieve(self, question: str, chat_id: str, top_k: int):
        q_emb = self.embedder.embed_query(question)
        matches = self.store.search(q_emb, top_k * 3, chat_id)
        
        print(f"[DEBUG] Retriever: Found {len(matches)} matches for chat_id={chat_id}")
        
        results = []
        for score, meta in matches:
            print(f"[DEBUG] Match: score={score:.4f}, threshold={settings.SIMILARITY_THRESHOLD}, filename={meta.get('filename', 'N/A')}")
            if score >= settings.SIMILARITY_THRESHOLD:
                meta["similarity_score"] = float(score)
                results.append(meta)
        
        print(f"[DEBUG] Returning {len(results)} results after threshold filter")
        return results[:top_k]

_retriever = None

def get_retriever():
    global _retriever
    if _retriever is None:
        _retriever = Retriever()
    return _retriever
