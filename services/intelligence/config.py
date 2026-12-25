from app.core.config import BaseServiceSettings

class IntelligenceSettings(BaseServiceSettings):
    qdrant_url: str = 'http://qdrant:6333'

    # CHAT MODEL (FROM GROQ)
    llm_base_url: str = 'https://api.groq.com/openai/v1'
    llm_api_key: str = ''
    llm_model: str = 'qwen/qwen3.8-27b'

    # EMBEDDING MODEL (FROM GEMINI)
    embedding_base_url: str = 'https://generativelanguage.googleapis.com/v1beta/openai'
    embedding_api_key: str = ''
    embedding_model: str = 'gemini-embedding-001'
    embedding_dimensions: int = 768  # (Gemini returns 768-dim vectors)

settings = IntelligenceSettings()
