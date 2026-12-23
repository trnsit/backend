from app.core.config import BaseServiceSettings

class IntelligenceSettings(BaseServiceSettings):
    ollama_base_url: str = 'http://host.docker.internal:11434'

    # 'host.docker.internal' is Docker's special DNS name that means "my real Windows computer outside Docker"
    # (opposite of localhost, which inside a container means the container itself).

    ollama_model: str = 'llama3'
    ollama_embedding_model: str = 'nomic-embed-text'

    qdrant_url: str = 'http://qdrant:6333'

settings = IntelligenceSettings()
