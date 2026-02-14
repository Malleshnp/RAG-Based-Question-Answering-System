from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from routes import router
from config import settings
import os

app = FastAPI(
    title="RAG Chat API",
    description="Chat-based Retrieval-Augmented Generation API",
    version="1.0.0"
)

# Mount static files (images, CSS, JS)
app.mount("/static", StaticFiles(directory="static"), name="static")

# Register API routes
app.include_router(router)

@app.get("/")
def root():
    # Serve the index.html file from static directory
    index_path = os.path.join(os.path.dirname(__file__), "static", "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {
        "status": "running",
        "message": "RAG Chat API is up"
    }
