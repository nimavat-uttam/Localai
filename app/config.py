from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    secret_key: str = Field(min_length=32)
    token_minutes: int = 60
    database_url: str = "sqlite:///./data/localai.db"
    chroma_dir: str = "./data/chroma"
    ollama_url: str = "http://localhost:11434"
    llm_model: str = "llama3.2"
    embed_model: str = "nomic-embed-text"
    temperature: float = 0.2
    num_ctx: int = 4096
    ai_timeout: float = 120
    max_pdf_mb: int = 10
    max_pdf_pages: int = 200


settings = Settings()
