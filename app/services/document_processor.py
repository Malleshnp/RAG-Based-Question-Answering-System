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
        print(f"[DEBUG] Processing document: {filename} (ID: {document_id})")
        
        ext = os.path.splitext(filename)[1].lower()
        if ext == ".pdf":
            try:
                with open(path, "rb") as f:
                    reader = PyPDF2.PdfReader(f)
                    total_pages = len(reader.pages)
                    print(f"[DEBUG] Extracting {total_pages} pages from PDF...")
                    full_text = []
                    for i, page in enumerate(reader.pages):
                        text = page.extract_text() or ""
                        full_text.append(text)
                        if (i + 1) % 10 == 0:
                            print(f"[DEBUG]   ... Extracted {i+1} pages")
                    
                    text = "\n".join(full_text)
            except Exception as e:
                print(f"[ERROR] Failed to extract PDF: {e}")
                raise
        else:
            text = self.extract_text(path, filename)
            
        chunks = self.chunk_text(text, {
            "document_id": document_id,
            "filename": filename,
            "chat_id": chat_id
        })
        
        print(f"[DEBUG] Done! Created {len(chunks)} chunks from {filename}")
        return chunks
