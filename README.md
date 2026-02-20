# 🚀 RAG-Based Question Answering System

A powerful, intelligent Retrieval-Augmented Generation (RAG) system that allows users to upload documents and have meaningful, context-aware conversations with their data. Built with **FastAPI**, **Ollama (Local LLMs)**, **Google Gemini**, and **FAISS**.

---

## ✨ Key Features

-   **📁 Multi-Document Support**: Upload PDFs and text files for analysis.
-   **🧠 Flexible LLM Integration: Supports local models (via Ollama) and cloud-based LLMs including OpenAI (GPT-4 / GPT-4o) and Google Gemini Pro, enabling easy model switching based on cost, latency, and privacy requirements.
-   **🔍 Efficient Retrieval**: Uses FAISS (Facebook AI Similarity Search) and Sentence-Transformers for lightning-fast semantic search.
-   **💬 Persistent Chat History**: Maintains conversation context using an SQLite database.
-   **⚡ Real-time Interface**: Modern, responsive web interface for seamless interaction.
-   **🛠️ Robust API**: Fully documented REST API for easy integration.

---

## 🛠️ Tech Stack

-   **Backend**: [FastAPI](https://fastapi.tiangolo.com/) (Python)
-   **LLM (Default)**: [Ollama](https://ollama.com/) (Supports Llama 3, Mistral, etc.)
-   **LLM (Alternative)**: [Google Gemini Pro](https://ai.google.dev/models/gemini)
-   **Vector Database**: [FAISS](https://github.com/facebookresearch/faiss)
-   **Embeddings**: [Sentence-Transformers](https://www.sbert.net/) (`all-MiniLM-L6-v2`)
-   **Database**: [SQLAlchemy](https://www.sqlalchemy.org/) (SQLite)
-   **Frontend**: HTML5, Vanilla CSS, Modern JavaScript

---

## 📂 Project Structure

```text
├── services/               # Core business logic
│   ├── document_processor.py # PDF/Text parsing & chunking
│   ├── embedding_service.py  # Text-to-vector conversion
│   ├── vector_store.py       # FAISS indexing & management
│   ├── retriever.py          # Semantic search logic
│   └── llm_service.py        # LLM integration (Ollama & Gemini)
├── static/                 # Frontend assets (HTML, CSS, JS)
├── uploads/                # Directory for uploaded documents
├── vector_db/              # Persistent FAISS index storage
├── main.py                 # FastAPI application entry point
├── routes.py               # API endpoint definitions
├── db.py                   # Database models & session management
├── config.py               # Application configuration
└── requirements.txt        # Python dependencies
```

---

## ⚙️ Installation & Setup

### 1. Clone the repository
```bash
git clone <repository-url>
cd rag-qa-system/app
```

### 2. Create a Virtual Environment
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Setup Ollama (Recommended)
If you wish to run models locally:
-   Download and install Ollama from [ollama.com](https://ollama.com/download).
-   Pull your preferred model (default is `llama3.2`):
    ```bash
    ollama pull llama3.2
    ```

### 5. Configure Environment Variables
Create a `.env` file in the root directory:
```env
# LLM Configuration
LLM_MODE=ollama                # Options: "ollama" or "gemini"
OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2
GOOGLE_API_KEY=your_gemini_key_if_using

# RAG Configuration
CHUNK_SIZE=500
CHUNK_OVERLAP=100
SIMILARITY_THRESHOLD=0.3
TOP_K_RESULTS=5

# Storage
UPLOAD_DIR=uploads
VECTOR_DB_DIR=vector_db
```

### 6. Run the Application
```bash
uvicorn main:app --reload
```
The app will be available at `http://127.0.0.1:8000`.

---

## 🚀 Usage

1.  Open your browser and navigate to `http://127.0.0.1:8000`.
2.  Start a **New Chat**.
3.  **Upload** your documents (PDFs or .txt).
4.  Type your **Question** in the chat box.
5.  Wait for the AI to retrieve relevant context and generate an answer!

---

## 🔌 API Endpoints

-   `POST /api/chat/new`: Initialize a new chat session.
-   `POST /api/upload`: Upload a document to a specific chat.
-   `POST /api/query`: Ask a question (Request body: `{"chat_id": "...", "question": "..."}`).
-   `DELETE /api/documents/{id}`: Remove a document from the vector store.
-   `DELETE /api/chats/{id}`: Delete a chat and its entire history.

---

## 🛡️ License

Distributed under the MIT License. See `LICENSE` for more information.
