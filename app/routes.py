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
        return {"chat_id": chat_id, "title": chat.title}
    finally:
        db.close()

@router.get("/chats")
def list_chats():
    db = SessionLocal()
    try:
        chats = db.query(Chat).order_by(Chat.created_at.desc()).all()
        return [{"id": c.id, "title": c.title, "created_at": c.created_at.isoformat()} for c in chats]
    finally:
        db.close()

@router.get("/chats/{chat_id}/messages")
def get_chat_messages(chat_id: str):
    db = SessionLocal()
    try:
        msgs = (
            db.query(Message)
            .filter(Message.chat_id == chat_id)
            .order_by(Message.created_at.asc())
            .all()
        )
        return [{"role": m.role, "content": m.content, "created_at": m.created_at.isoformat()} for m in msgs]
    finally:
        db.close()

@router.put("/chats/{chat_id}")
def update_chat(chat_id: str, data: dict):
    db = SessionLocal()
    try:
        chat = db.query(Chat).filter(Chat.id == chat_id).first()
        if not chat:
            raise HTTPException(404, "Chat not found")
        if "title" in data:
            chat.title = data["title"]
        db.commit()
        return {"status": "updated"}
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

from fastapi.responses import StreamingResponse
import json

@router.post("/query")
async def query(q: dict):
    chat_id = q["chat_id"]
    question = q["question"]

    history = get_chat_history(chat_id)
    augmented = f"{history}\nUser: {question}"

    chunks = retriever.retrieve(question, chat_id, q.get("top_k", settings.TOP_K_RESULTS))
    
    # Save the user message immediately
    db = SessionLocal()
    db.add(Message(chat_id=chat_id, role="user", content=question))
    db.commit()
    db.close()

    async def event_generator():
        full_answer = ""
        # We need a way to pass chunks/sources as well, but for simplicity of "typing" 
        # we stream the text and send sources at the end or in a header.
        # Here we yield raw text chunks.
        for text in llm.generate(augmented, chunks, stream=True):
            full_answer += text
            yield text
        
        # Save assistant message once finished
        db = SessionLocal()
        db.add(Message(chat_id=chat_id, role="assistant", content=full_answer))
        db.commit()
        db.close()

    return StreamingResponse(event_generator(), media_type="text/plain")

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
