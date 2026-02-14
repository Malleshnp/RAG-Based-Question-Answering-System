from fastapi import APIRouter, UploadFile, File, HTTPException
import uuid, os
from db import SessionLocal, Chat, Message
from services.document_processor import DocumentProcessor
from services.embedding_service import get_embedding_service
from services.vector_store import get_vector_store
from services.retriever import get_retriever
from services.llm_service import get_llm_service
from config import settings

router = APIRouter(prefix="/api")

doc_proc = DocumentProcessor()
embedder = get_embedding_service()
store = get_vector_store(embedder.dim())
retriever = get_retriever()
llm = get_llm_service()

def get_chat_history(chat_id: str, limit: int = 6):
    db = SessionLocal()
    try:
        msgs = (
            db.query(Message)
            .filter(Message.chat_id == chat_id)
            .order_by(Message.created_at.desc())
            .limit(limit)
            .all()
        )
        return "\n".join(f"{m.role}: {m.content}" for m in reversed(msgs))
    finally:
        db.close()

@router.post("/chat/new")
def new_chat():
    db = SessionLocal()
    try:
        chat = Chat(title="New Chat")
        db.add(chat)
        db.commit()
        db.refresh(chat)
        chat_id = chat.id  # Access the ID before closing the session
        return {"chat_id": chat_id}
    finally:
        db.close()

@router.post("/upload")
async def upload(chat_id: str, file: UploadFile = File(...)):
    doc_id = str(uuid.uuid4())
    path = os.path.join(settings.UPLOAD_DIR, f"{doc_id}_{file.filename}")

    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(413, "File too large")

    with open(path, "wb") as f:
        f.write(content)

    chunks = doc_proc.process_document(path, file.filename, doc_id, chat_id)
    embeddings = embedder.embed_batch([c["text"] for c in chunks])
    store.add(embeddings, chunks)
    store.save()

    return {"document_id": doc_id}

@router.post("/query")
async def query(q: dict):
    chat_id = q["chat_id"]
    question = q["question"]

    history = get_chat_history(chat_id)
    augmented = f"{history}\nUser: {question}"

    chunks = retriever.retrieve(augmented, chat_id, q.get("top_k", 5))
    
    if not chunks:
        answer = ("I couldn't find relevant information in your uploaded documents to answer this question. "
                 "Please upload documents related to your query, or rephrase your question.")
    else:
        answer = llm.generate(augmented, chunks)

    db = SessionLocal()
    db.add(Message(chat_id=chat_id, role="user", content=question))
    db.add(Message(chat_id=chat_id, role="assistant", content=answer))
    db.commit()
    db.close()

    return {"answer": answer, "sources": chunks}

@router.delete("/documents/{document_id}")
def delete_document(document_id: str):
    store.delete_document(document_id)
    store.save()
    return {"status": "deleted"}

@router.delete("/chats/{chat_id}")
def delete_chat(chat_id: str):
    db = SessionLocal()
    db.query(Message).filter(Message.chat_id == chat_id).delete()
    db.query(Chat).filter(Chat.id == chat_id).delete()
    db.commit()
    db.close()

    store.delete_chat(chat_id)
    store.save()

    return {"status": "chat deleted"}
