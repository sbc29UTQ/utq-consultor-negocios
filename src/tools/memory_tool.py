"""
Herramienta de gestión de memoria (programación funcional).
"""
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime
from src.models.schemas import (
    ShortMemory, LongMemoryEntry, UserProfile,
    IntentType, TopicCategory, ConversationMessage
)
from src.config.settings import settings

# Importación condicional de Supabase
try:
    from supabase import create_client, Client
    SUPABASE_AVAILABLE = True
except ImportError:
    SUPABASE_AVAILABLE = False
    Client = None


# ===== CLIENTE SUPABASE =====

def create_supabase_client() -> Optional[Any]:
    """Crea un cliente de Supabase si está configurado."""
    if not settings.long_memory_enabled:
        return None

    if not SUPABASE_AVAILABLE:
        print("⚠️  Supabase no está instalado. Memoria de largo plazo deshabilitada.")
        return None

    if not settings.supabase_url or not settings.supabase_key:
        print("⚠️  Credenciales de Supabase no configuradas.")
        return None

    try:
        client = create_client(settings.supabase_url, settings.supabase_key)
        print("✅ Conexión a Supabase establecida.")
        return client
    except Exception as e:
        print(f"❌ Error conectando a Supabase: {e}")
        return None


# ===== MEMORIA DE CORTO PLAZO =====

def create_short_memory() -> ShortMemory:
    """Crea una nueva instancia de memoria de corto plazo."""
    return ShortMemory()


def add_message_to_memory(
    memory: ShortMemory,
    role: str,
    content: str,
    metadata: Dict[str, Any] = None
) -> ShortMemory:
    """
    Agrega un mensaje a la memoria de corto plazo (inmutable).

    Args:
        memory: Memoria actual
        role: 'user' o 'assistant'
        content: Contenido del mensaje
        metadata: Metadata adicional

    Returns:
        Nueva memoria con el mensaje agregado
    """
    message = ConversationMessage(
        role=role,
        content=content,
        metadata=metadata or {}
    )

    new_messages = memory.messages + [message]

    # Limitar tamaño
    if len(new_messages) > settings.short_memory_max_messages:
        new_messages = new_messages[-settings.short_memory_max_messages:]

    return ShortMemory(
        current_intent=memory.current_intent,
        current_topic=memory.current_topic,
        current_framework=memory.current_framework,
        messages=new_messages,
        context_variables=memory.context_variables.copy()
    )


def get_recent_messages(
    memory: ShortMemory,
    n: int = 5
) -> List[ConversationMessage]:
    """
    Obtiene los últimos N mensajes.

    Args:
        memory: Memoria actual
        n: Número de mensajes

    Returns:
        Lista de mensajes recientes
    """
    return memory.messages[-n:] if len(memory.messages) > n else memory.messages


def get_context_as_text(memory: ShortMemory, n: int = 5) -> str:
    """
    Obtiene el contexto reciente como string formateado.

    Args:
        memory: Memoria actual
        n: Número de mensajes recientes

    Returns:
        Contexto formateado
    """
    recent = get_recent_messages(memory, n)
    context_lines = []

    for msg in recent:
        prefix = "👤 Usuario:" if msg.role == "user" else "🤖 Asistente:"
        context_lines.append(f"{prefix} {msg.content}")

    return "\n".join(context_lines)


def update_memory_context(
    memory: ShortMemory,
    **kwargs
) -> ShortMemory:
    """
    Actualiza variables de contexto (inmutable).

    Args:
        memory: Memoria actual
        **kwargs: Variables a actualizar

    Returns:
        Nueva memoria con contexto actualizado
    """
    new_context = memory.context_variables.copy()
    new_context.update(kwargs)

    return ShortMemory(
        current_intent=memory.current_intent,
        current_topic=memory.current_topic,
        current_framework=memory.current_framework,
        messages=memory.messages.copy(),
        context_variables=new_context
    )


def get_context_variable(
    memory: ShortMemory,
    key: str,
    default: Any = None
) -> Any:
    """Obtiene una variable de contexto."""
    return memory.context_variables.get(key, default)


def clear_short_memory() -> ShortMemory:
    """Crea una memoria de corto plazo vacía."""
    return ShortMemory()


# ===== MEMORIA DE LARGO PLAZO (SUPABASE) =====

def save_interaction(
    supabase_client: Any,
    user_id: str,
    session_id: str,
    user_message: str,
    agent_response: str,
    intent: IntentType,
    topic: Optional[TopicCategory] = None,
    framework_used: Optional[str] = None,
    analysis_summary: Optional[str] = None,
    metadata: Dict[str, Any] = None
) -> bool:
    """
    Guarda una interacción en la memoria de largo plazo.

    Args:
        supabase_client: Cliente de Supabase
        user_id: ID del usuario
        session_id: ID de la sesión
        user_message: Mensaje del usuario
        agent_response: Respuesta del agente
        intent: Intención detectada
        topic: Tema clasificado
        framework_used: Framework utilizado
        analysis_summary: Resumen del análisis
        metadata: Metadata adicional

    Returns:
        True si se guardó exitosamente
    """
    if not supabase_client:
        return False

    entry = LongMemoryEntry(
        user_id=user_id,
        session_id=session_id,
        intent=intent,
        topic=topic,
        framework_used=framework_used,
        user_message=user_message,
        agent_response=agent_response,
        analysis_summary=analysis_summary,
        metadata=metadata or {}
    )

    try:
        data = entry.model_dump(mode='json', exclude=['id'])
        # Convertir enums a strings
        if data.get('intent'):
            data['intent'] = data['intent'] if isinstance(data['intent'], str) else data['intent'].value
        if data.get('topic'):
            data['topic'] = data['topic'] if isinstance(data['topic'], str) else data['topic'].value

        supabase_client.table("interactions").insert(data).execute()
        return True
    except Exception as e:
        print(f"❌ Error guardando interacción: {e}")
        return False


def get_user_history(
    supabase_client: Any,
    user_id: str,
    limit: int = 10,
    intent_filter: Optional[IntentType] = None
) -> List[LongMemoryEntry]:
    """
    Obtiene el historial de interacciones del usuario.

    Args:
        supabase_client: Cliente de Supabase
        user_id: ID del usuario
        limit: Número máximo de entradas
        intent_filter: Filtrar por intención

    Returns:
        Lista de entradas de memoria
    """
    if not supabase_client:
        return []

    try:
        query = supabase_client.table("interactions").select("*").eq("user_id", user_id)

        if intent_filter:
            query = query.eq("intent", intent_filter.value)

        result = query.order("timestamp", desc=True).limit(limit).execute()
        return [LongMemoryEntry(**item) for item in result.data]
    except Exception as e:
        print(f"❌ Error obteniendo historial: {e}")
        return []


def get_user_profile(
    supabase_client: Any,
    user_id: str
) -> Optional[UserProfile]:
    """Obtiene el perfil del usuario."""
    if not supabase_client:
        return None

    try:
        result = supabase_client.table("user_profiles").select("*").eq("user_id", user_id).execute()
        if result.data:
            return UserProfile(**result.data[0])
        return None
    except Exception as e:
        print(f"❌ Error obteniendo perfil: {e}")
        return None


def update_user_profile(
    supabase_client: Any,
    user_id: str,
    **updates
) -> bool:
    """Actualiza el perfil del usuario."""
    if not supabase_client:
        return False

    try:
        profile = get_user_profile(supabase_client, user_id)

        if profile:
            supabase_client.table("user_profiles").update(updates).eq("user_id", user_id).execute()
        else:
            new_profile = UserProfile(user_id=user_id, **updates)
            data = new_profile.model_dump(mode='json')
            supabase_client.table("user_profiles").insert(data).execute()

        return True
    except Exception as e:
        print(f"❌ Error actualizando perfil: {e}")
        return False


def search_similar_interactions(
    supabase_client: Any,
    user_id: str,
    query: str,
    limit: int = 5
) -> List[LongMemoryEntry]:
    """
    Busca interacciones similares.

    Args:
        supabase_client: Cliente de Supabase
        user_id: ID del usuario
        query: Término de búsqueda
        limit: Número máximo de resultados

    Returns:
        Lista de interacciones similares
    """
    if not supabase_client:
        return []

    try:
        result = supabase_client.table("interactions")\
            .select("*")\
            .eq("user_id", user_id)\
            .ilike("user_message", f"%{query}%")\
            .limit(limit)\
            .execute()

        return [LongMemoryEntry(**item) for item in result.data]
    except Exception as e:
        print(f"❌ Error en búsqueda: {e}")
        return []
