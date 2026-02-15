from .embedding_service import get_embedding_service
from .vector_store import get_vector_store
from config import settings

class Retriever:
    def __init__(self):
        self.embedder = get_embedding_service()
        self.store = get_vector_store(self.embedder.dim())

    def retrieve(self, question: str, chat_id: str, top_k: int):
        # We only embed the actual question to avoid history noise during vector search
        q_emb = self.embedder.embed_query(question)
        matches = self.store.search(q_emb, top_k * 5, chat_id)
        
        print(f"[DEBUG] Retriever: Question='{question[:50]}...', ChatID={chat_id}")
        print(f"[DEBUG] VectorStore returned {len(matches)} potential matches")
        
        results = []
        for score, meta in matches:
            # Strict filtering: Ensure the result belongs to the requested chat
            if meta.get("chat_id") != chat_id:
                continue

            print(f"[DEBUG] Found: score={score:.4f}, file={meta.get('filename')}, text={meta.get('text', '')[:100]}...")
            
            if score >= settings.SIMILARITY_THRESHOLD:
                meta["similarity_score"] = float(score)
                results.append(meta)
        
        print(f"[DEBUG] Final Results: {len(results)} chunks passed threshold ({settings.SIMILARITY_THRESHOLD})")
        return results[:top_k]

_retriever = None

def get_retriever():
    global _retriever
    if _retriever is None:
        _retriever = Retriever()
    return _retriever
