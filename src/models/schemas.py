"""
Esquemas de datos del sistema usando Pydantic.
"""
from typing import List, Optional, Dict, Any, Literal
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum


class IntentType(str, Enum):
    """Tipos de intención del usuario."""
    DIAGNOSTICAR = "diagnosticar"
    USAR = "usar"
    ANALIZAR = "analizar"
    RECOMENDAR = "recomendar"
    GENERAL = "general"


class TopicCategory(str, Enum):
    """Categorías temáticas de negocio."""
    ESTRATEGIA = "estrategia"
    PROCESOS = "procesos"
    INNOVACION = "innovacion"
    GENERAL = "general"


class FrameworkComponent(BaseModel):
    """Componente de un framework."""
    name: str
    description: str
    questions: List[str] = []


class Framework(BaseModel):
    """Modelo de un framework de negocio."""
    id: str
    name: str
    category: TopicCategory
    description: str
    use_cases: List[str] = []
    components: List[FrameworkComponent] = []
    steps: List[str] = []
    image_url: Optional[str] = None


class FrameworkCatalog(BaseModel):
    """Catálogo completo de frameworks."""
    frameworks: List[Framework]


class UserIntent(BaseModel):
    """Intención detectada del usuario."""
    intent: IntentType
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str
    extracted_entities: Dict[str, Any] = {}


class TopicClassification(BaseModel):
    """Clasificación temática de la consulta."""
    topic: TopicCategory
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str
    subtopics: List[str] = []


class FrameworkRecommendation(BaseModel):
    """Recomendación de framework."""
    framework: Framework
    relevance_score: float = Field(ge=0.0, le=1.0)
    reasoning: str
    next_steps: List[str] = []


class Analysis(BaseModel):
    """Análisis y retroalimentación sobre contenido del usuario."""
    summary: str
    strengths: List[str] = []
    weaknesses: List[str] = []
    opportunities: List[str] = []
    recommendations: List[str] = []
    next_actions: List[str] = []


class AgentResponse(BaseModel):
    """Respuesta estructurada del agente."""
    intent: IntentType
    topic: Optional[TopicCategory] = None
    framework: Optional[Framework] = None
    analysis: Optional[Analysis] = None
    message: str
    recommendations: List[str] = []
    next_question: Optional[str] = None
    follow_up_actions: List[str] = []
    timestamp: datetime = Field(default_factory=datetime.now)


class ConversationMessage(BaseModel):
    """Mensaje en la conversación."""
    role: Literal["user", "assistant"]
    content: str
    timestamp: datetime = Field(default_factory=datetime.now)
    metadata: Dict[str, Any] = {}


class ShortMemory(BaseModel):
    """Memoria de corto plazo (contexto de sesión)."""
    current_intent: Optional[IntentType] = None
    current_topic: Optional[TopicCategory] = None
    current_framework: Optional[str] = None  # framework ID
    messages: List[ConversationMessage] = []
    context_variables: Dict[str, Any] = {}

    def add_message(self, role: str, content: str, metadata: Dict[str, Any] = None):
        """Agrega un mensaje a la memoria corta."""
        message = ConversationMessage(
            role=role,
            content=content,
            metadata=metadata or {}
        )
        self.messages.append(message)

    def get_recent_messages(self, n: int = 5) -> List[ConversationMessage]:
        """Obtiene los últimos N mensajes."""
        return self.messages[-n:] if len(self.messages) > n else self.messages

    def clear(self):
        """Limpia la memoria de corto plazo."""
        self.messages = []
        self.context_variables = {}


class LongMemoryEntry(BaseModel):
    """Entrada de memoria de largo plazo."""
    id: Optional[str] = None
    user_id: str
    session_id: str
    timestamp: datetime = Field(default_factory=datetime.now)
    intent: IntentType
    topic: Optional[TopicCategory] = None
    framework_used: Optional[str] = None
    user_message: str
    agent_response: str
    analysis_summary: Optional[str] = None
    metadata: Dict[str, Any] = {}


class UserProfile(BaseModel):
    """Perfil del usuario en memoria de largo plazo."""
    user_id: str
    created_at: datetime = Field(default_factory=datetime.now)
    last_interaction: datetime = Field(default_factory=datetime.now)
    total_interactions: int = 0
    frameworks_used: List[str] = []
    topics_of_interest: List[TopicCategory] = []
    preferences: Dict[str, Any] = {}
