import sys
sys.path.insert(0, '.')

from services.embedding_service import get_embedding_service
from services.vector_store import get_vector_store
from services.retriever import get_retriever
from config import settings

# Test the retrieval pipeline
embedder = get_embedding_service()
store = get_vector_store(embedder.dim())
retriever = get_retriever()

print(f"Vector store has {store.index.ntotal} vectors")
print(f"Metadata has {len(store.metadata)} items")
print(f"SIMILARITY_THRESHOLD: {settings.SIMILARITY_THRESHOLD}")

# Test query
test_query = "report table"
print(f"\nTesting query: '{test_query}'")

# Get embedding
q_emb = embedder.embed_query(test_query)
print(f"Query embedding shape: {q_emb.shape}")

# Search without threshold
scores, ids = store.index.search(q_emb.reshape(1, -1).astype("float32"), 10)
print(f"\nTop 10 raw scores:")
for i, (score, idx) in enumerate(zip(scores[0], ids[0])):
    if idx >= 0 and idx < len(store.metadata):
        meta = store.metadata[idx]
        print(f"  {i+1}. Score: {score:.4f}, File: {meta.get('filename', 'N/A')}, Text: {meta.get('text', '')[:100]}...")

# Now test with retriever
print(f"\n\nRetriever results with threshold {settings.SIMILARITY_THRESHOLD}:")
results = retriever.retrieve(test_query, "test-chat-id", 5)
print(f"Found {len(results)} results after filtering")
for i, chunk in enumerate(results):
    print(f"  {i+1}. Score: {chunk.get('similarity_score', 'N/A'):.4f}, File: {chunk.get('filename', 'N/A')}")
