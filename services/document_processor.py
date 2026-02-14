import PyPDF2
import os
from typing import List, Dict
from config import settings

class DocumentProcessor:

    def extract_text(self, file_path: str, filename: str) -> str:
        ext = os.path.splitext(filename)[1].lower()

        if ext == ".pdf":
            with open(file_path, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                return "\n".join(page.extract_text() or "" for page in reader.pages)

        if ext == ".txt":
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()

        raise ValueError("Unsupported file type")

    def chunk_text(self, text: str, metadata: Dict) -> List[Dict]:
        chunks = []
        start = 0
        idx = 0

        while start < len(text):
            end = start + settings.CHUNK_SIZE
            chunk = text[start:end].strip()

            if chunk:
                chunks.append({
                    "text": chunk,
                    "chunk_index": idx,
                    **metadata
                })
                idx += 1

            start = end - settings.CHUNK_OVERLAP

        return chunks

    def process_document(
        self,
        path: str,
        filename: str,
        document_id: str,
        chat_id: str
    ):
        text = self.extract_text(path, filename)
        return self.chunk_text(text, {
            "document_id": document_id,
            "filename": filename,
            "chat_id": chat_id
        })
