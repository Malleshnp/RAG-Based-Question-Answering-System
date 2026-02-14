import os
import requests
from typing import List, Dict
from config import settings

class LLMService:
    """Handles interaction with LLM for answer generation - supports Ollama local LLMs"""
    
    def __init__(self):
        self.mode = os.getenv("LLM_MODE", "ollama")  # "ollama" for local
        self.ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")
        self.ollama_model = os.getenv("OLLAMA_MODEL", "llama3.2")
        
        if self.mode == "ollama":
            self._init_ollama()
        
        print(f"LLM Service initialized in {self.mode} mode")
    
    def _init_ollama(self):
        """Initialize Ollama local LLM"""
        try:
            # Test Ollama connection
            response = requests.get(f"{self.ollama_url}/api/tags", timeout=5)
            if response.status_code == 200:
                models = response.json().get('models', [])
                model_names = [m['name'] for m in models]
                print(f"✅ Ollama connected! Available models: {model_names}")
                
                # Check if our preferred model is available
                if not any(self.ollama_model in name for name in model_names):
                    print(f"⚠️  Model '{self.ollama_model}' not found. You can pull it with: ollama pull {self.ollama_model}")
                else:
                    print(f"✅ Using model: {self.ollama_model}")
            else:
                print(f"⚠️  Ollama server responded with status {response.status_code}")
        except requests.exceptions.ConnectionError:
            print(f"❌ Cannot connect to Ollama at {self.ollama_url}")
            print("   Please install Ollama from: https://ollama.com/download")
            print("   Or start the Ollama server if already installed")
        except Exception as e:
            print(f"⚠️  Ollama init error: {e}")
    
    def generate(self, question: str, context_chunks: List[Dict]) -> str:
        """Generate an answer using Ollama local LLM"""
        if not context_chunks:
            return ("I don't have enough information to answer this question. "
                   "Please make sure you've uploaded relevant documents.")
        
        # Build context
        context_parts = []
        for i, chunk in enumerate(context_chunks, 1):
            context_parts.append(
                f"[Source {i}: {chunk.get('filename', 'Unknown')}, Chunk {chunk.get('chunk_index', i)}]\n"
                f"{chunk.get('text', '')}"
            )
        
        context = "\n\n".join(context_parts)
        prompt = self._build_prompt(question, context)
        
        return self._generate_ollama(prompt, question, context, context_chunks)
    
    def _generate_ollama(self, full_prompt: str, question: str, context: str, chunks: List[Dict]) -> str:
        """Generate using Ollama"""
        try:
            # Call Ollama API
            response = requests.post(
                f"{self.ollama_url}/api/generate",
                json={
                    "model": self.ollama_model,
                    "prompt": full_prompt,
                    "stream": False,
                    "options": {
                        "temperature": float(os.getenv("LLM_TEMPERATURE", "0.7")),
                        "num_predict": int(os.getenv("LLM_MAX_TOKENS", "512"))
                    }
                },
                timeout=60  # Allow time for generation
            )
            
            if response.status_code == 200:
                result = response.json()
                answer = result.get('response', '').strip()
                return answer if answer else "I couldn't generate an answer from the provided information."
            else:
                return f"Error: Ollama returned status {response.status_code}"
                
        except requests.exceptions.ConnectionError:
            # Fallback: show a well-formatted summary of retrieved information
            return self._fallback_response(question, chunks)
        except Exception as e:
            print(f"Generation error: {e}")
            return self._fallback_response(question, chunks)
    
    def _fallback_response(self, question: str, chunks: List[Dict]) -> str:
        """Create a well-formatted response when LLM is unavailable"""
        response = f"📝 **Answer to: {question}**\n\n"
        response += "I found the following relevant information from your documents:\n\n"
        
        for i, chunk in enumerate(chunks[:5], 1):  # Show top 5 chunks
            filename = chunk.get('filename', 'Unknown')
            chunk_idx = chunk.get('chunk_index', '?')
            text = chunk.get('text', '')[:300]  # First 300 chars
            score = chunk.get('similarity_score', 0)
            
            response += f"**{i}. From {filename} (Chunk {chunk_idx})** [Relevance: {score:.2f}]\n"
            response += f"{text}...\n\n"
        
        response += "\n💡 *Note: Ollama LLM server not available. Install from https://ollama.com or start the service.*"
        return response
    
    def _build_prompt(self, question: str, context: str) -> str:
        """Build a prompt for the LLM"""
        prompt = f"""You are a helpful AI assistant that answers questions based on provided document context.

Context from documents:
{context}

Question: {question}

Instructions:
- Answer the question using ONLY the information from the context above
- Be direct and concise
- If the context doesn't contain the answer, say so clearly
- Cite which source you're referencing when possible
- Don't make up information

Answer:"""
        
        return prompt

# Singleton instance
_llm_service = None

def get_llm_service() -> LLMService:
    """Get or create the singleton LLM service instance"""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service
