import os
import requests
from typing import List, Dict
from config import settings
import json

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
    
    def generate(self, question: str, context_chunks: List[Dict], stream: bool = False):
        """Generate an answer using Ollama local LLM"""
        # Build context from chunks if available
        context_parts = []
        if context_chunks:
            for i, chunk in enumerate(context_chunks, 1):
                context_parts.append(
                    f"[Source {i}: {chunk.get('filename', 'Unknown')}, Chunk {chunk.get('chunk_index', i)}]\n"
                    f"{chunk.get('text', '')}"
                )
        
        context = "\n\n".join(context_parts) if context_parts else "No specific document context provided."
        prompt = self._build_prompt(question, context, has_context=bool(context_chunks))
        
        if stream:
            return self._generate_ollama_stream(prompt)
        else:
            return self._generate_ollama(prompt, question, chunks=context_chunks)

    def _generate_ollama(self, full_prompt: str, question: str, chunks: List[Dict]) -> str:
        """Non-streaming generation with Ollama"""
        try:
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
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                answer = result.get('response', '').strip()
                return answer if answer else "I couldn't generate an answer."
            else:
                return f"Error: Ollama returned status {response.status_code}"
                
        except Exception as e:
            print(f"Generation error: {e}")
            return self._fallback_response(question, chunks)

    def _generate_ollama_stream(self, full_prompt: str):
        """Streaming generation with Ollama"""
        try:
            response = requests.post(
                f"{self.ollama_url}/api/generate",
                json={
                    "model": self.ollama_model,
                    "prompt": full_prompt,
                    "stream": True,
                    "options": {
                        "temperature": float(os.getenv("LLM_TEMPERATURE", "0.7")),
                        "num_predict": int(os.getenv("LLM_MAX_TOKENS", "512"))
                    }
                },
                stream=True,
                timeout=60
            )
            
            if response.status_code == 200:
                for line in response.iter_lines():
                    if line:
                        chunk = json.loads(line.decode('utf-8'))
                        text = chunk.get('response', '')
                        if text:
                            yield text
                        if chunk.get('done'):
                            break
            else:
                yield f"Error: Ollama returned status {response.status_code}"
                
        except Exception as e:
            print(f"Streaming error: {e}")
            yield f"\n⚠️ [Stream Error]: {str(e)}"
    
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
    
    def _build_prompt(self, question: str, context: str, has_context: bool) -> str:
        """Build a prompt for the LLM"""
        if not has_context:
            prompt = f"""You are a helpful and friendly AI assistant. 
The user hasn't uploaded any documents related to this specific query yet, or the query is a general interaction.

Question/Greeting: {question}

Instructions:
- Respond with a brief greeting (like 'hi', 'hello') ONLY if the user explicitly greeted you in their current message.
- NEVER use time-based greetings ("Good morning", "Good afternoon", "Good evening", "Good night").
- Prioritize the CURRENT input above all else. Use history ONLY for context.
- Use encouraging feedback (e.g., "Good question!", "Excellent!") appropriately.
- SPACING: Use ONLY single newlines. Double newlines ONLY for new paragraphs. No triple+ newlines.
- Be concise.

Answer:"""
        else:
            prompt = f"""You are a helpful AI assistant that answers questions based on provided document context.

Context from documents:
{context}

Question: {question}

Instructions:
- Answer the current question using ONLY the provided context. 
- If the specific answer is not in the context, but related context is present, use that to be as helpful as possible without hallucinating.
- DO NOT simply repeat general definitions (like "types of AI") if the user is asking about something specific like the "Future of AI".
- Look for keywords in the context that match the question's intent. 
- SPACING: Use SINGLE newlines between most lines. Use DOUBLE newlines ONLY to separate distinct paragraphs.
- Be direct, concise, and professional.
- Cite specific sources by their label (e.g., [Source 1]) when referencing their content.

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
