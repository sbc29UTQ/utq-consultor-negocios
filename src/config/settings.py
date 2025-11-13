"""
Configuración global del agente consultor de negocios.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    """Configuración del sistema cargada desde variables de entorno."""

    # Google Cloud / Vertex AI
    google_project_id: Optional[str] = None
    google_location: str = "us-central1"
    google_application_credentials: Optional[str] = None

    # Gemini API (alternativa)
    google_api_key: Optional[str] = None

    # Model Configuration
    gemini_model: str = "gemini-1.5-pro"
    temperature: float = 0.7
    max_output_tokens: int = 8192

    # Supabase Configuration
    supabase_url: Optional[str] = None
    supabase_key: Optional[str] = None

    # Agent Configuration
    agent_name: str = "UTQ Consultor de Negocios"
    agent_language: str = "es"
    debug_mode: bool = False

    # Memory Configuration
    short_memory_max_messages: int = 20
    long_memory_enabled: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )


# Singleton instance
settings = Settings()
