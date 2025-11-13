"""
Agente Orquestador Principal (programación funcional).

El orquestador coordina todos los sub-agentes y herramientas para procesar
las consultas del usuario de forma inteligente.
"""
from typing import Any, Tuple, Dict, Optional
from datetime import datetime

# Importar schemas
from src.models.schemas import (
    ShortMemory, AgentResponse, IntentType, TopicCategory,
    FrameworkCatalog
)

# Importar herramientas
import src.tools.memory_tool as memory
import src.tools.framework_catalog as catalog_tool
import src.tools.response_builder as response_builder

# Importar sub-agentes
import src.agents.intent_handler as intent_agent
import src.agents.topic_classifier as topic_agent
import src.agents.framework_selector as framework_agent
import src.agents.analyzer as analyzer_agent


# ===== ESTADO DEL SISTEMA =====

def create_system_state(
    user_id: str = "default_user",
    session_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Crea el estado inicial del sistema.

    Args:
        user_id: ID del usuario
        session_id: ID de la sesión

    Returns:
        Diccionario con el estado del sistema
    """
    return {
        "user_id": user_id,
        "session_id": session_id or f"session_{datetime.now().isoformat()}",
        "genai_client": intent_agent.create_genai_client(),
        "supabase_client": memory.create_supabase_client(),
        "catalog": catalog_tool.load_catalog(),
        "short_memory": memory.create_short_memory()
    }


# ===== PROCESAMIENTO DE MENSAJES =====

def process_message(
    state: Dict[str, Any],
    user_message: str
) -> Tuple[AgentResponse, Dict[str, Any]]:
    """
    Procesa un mensaje del usuario y retorna la respuesta del agente.

    Este es el punto de entrada principal del orquestador.

    Args:
        state: Estado actual del sistema
        user_message: Mensaje del usuario

    Returns:
        Tupla (respuesta del agente, nuevo estado)
    """
    # 1. Agregar mensaje del usuario a la memoria
    new_memory = memory.add_message_to_memory(
        state["short_memory"],
        role="user",
        content=user_message
    )

    # 2. Obtener contexto conversacional
    context = memory.get_context_as_text(new_memory, n=3)

    # 3. Detectar intención del usuario
    user_intent = intent_agent.detect_intent(
        state["genai_client"],
        user_message,
        context
    )

    print(f"🎯 Intención detectada: {user_intent.intent.value} (confianza: {user_intent.confidence:.2f})")
    print(f"   Razonamiento: {user_intent.reasoning}")

    # 4. Clasificar tema
    topic_classification = topic_agent.classify_topic(
        state["genai_client"],
        user_message,
        context
    )

    print(f"📂 Tema identificado: {topic_classification.topic.value} (confianza: {topic_classification.confidence:.2f})")

    # 5. Ejecutar flujo según la intención
    if user_intent.intent == IntentType.DIAGNOSTICAR:
        response = _handle_diagnostic(
            state,
            user_message,
            topic_classification.topic,
            context
        )

    elif user_intent.intent == IntentType.USAR:
        response = _handle_use_framework(
            state,
            user_message,
            topic_classification.topic,
            user_intent.extracted_entities,
            context
        )

    elif user_intent.intent == IntentType.ANALIZAR:
        response = _handle_analysis(
            state,
            user_message,
            topic_classification.topic,
            context
        )

    elif user_intent.intent == IntentType.RECOMENDAR:
        response = _handle_recommendation(
            state,
            user_message,
            topic_classification.topic,
            context
        )

    else:  # GENERAL
        response = _handle_general(
            state,
            user_message
        )

    # 6. Agregar respuesta del agente a la memoria
    response_text = response_builder.format_response_as_text(response)
    new_memory = memory.add_message_to_memory(
        new_memory,
        role="assistant",
        content=response_text
    )

    # 7. Actualizar contexto de memoria
    new_memory = memory.update_memory_context(
        new_memory,
        current_intent=user_intent.intent,
        current_topic=topic_classification.topic,
        current_framework=response.framework.id if response.framework else None
    )

    # 8. Guardar interacción en memoria de largo plazo
    if state["supabase_client"]:
        memory.save_interaction(
            state["supabase_client"],
            user_id=state["user_id"],
            session_id=state["session_id"],
            user_message=user_message,
            agent_response=response_text,
            intent=user_intent.intent,
            topic=topic_classification.topic,
            framework_used=response.framework.id if response.framework else None,
            analysis_summary=response.analysis.summary if response.analysis else None
        )

    # 9. Actualizar estado
    new_state = state.copy()
    new_state["short_memory"] = new_memory

    return response, new_state


# ===== HANDLERS POR INTENCIÓN =====

def _handle_diagnostic(
    state: Dict[str, Any],
    user_message: str,
    topic: TopicCategory,
    context: str
) -> AgentResponse:
    """Maneja la intención de diagnosticar."""
    print("🔍 Ejecutando flujo de diagnóstico...")

    # Seleccionar framework apropiado
    framework_recommendation = framework_agent.select_framework(
        state["genai_client"],
        state["catalog"],
        user_message,
        topic,
        context
    )

    # Construir mensaje de diagnóstico
    message = f"""Entiendo que estás buscando orientación en el área de **{topic.value}**.

Basándome en tu situación, te recomiendo usar el framework **{framework_recommendation.framework.name}**.

**¿Por qué este framework?**
{framework_recommendation.reasoning}

Este framework te ayudará a estructurar tu análisis y tomar decisiones informadas."""

    return response_builder.build_diagnostic_response(
        message=message,
        topic=topic,
        next_question=f"¿Te gustaría que te guíe paso a paso con {framework_recommendation.framework.name}?",
        recommendations=[
            f"Explora los {len(framework_recommendation.framework.components)} componentes del {framework_recommendation.framework.name}",
            "Identifica cuál es tu objetivo principal antes de comenzar"
        ]
    )


def _handle_use_framework(
    state: Dict[str, Any],
    user_message: str,
    topic: TopicCategory,
    extracted_entities: Dict[str, Any],
    context: str
) -> AgentResponse:
    """Maneja la intención de usar un framework."""
    print("📊 Ejecutando flujo de uso de framework...")

    # Intentar identificar el framework mencionado
    framework_name = extracted_entities.get("framework_mentioned")
    framework = None

    if framework_name:
        framework = catalog_tool.get_framework_by_name(state["catalog"], framework_name)

    # Si no se identificó, seleccionar el más apropiado
    if not framework:
        framework_recommendation = framework_agent.select_framework(
            state["genai_client"],
            state["catalog"],
            user_message,
            topic,
            context
        )
        framework = framework_recommendation.framework

    # Obtener detalles del framework
    framework_details = catalog_tool.get_framework_details(state["catalog"], framework.id)

    # Construir mensaje guía
    message = f"""Perfecto, te voy a guiar con **{framework.name}**.

{framework.description}

Este framework consta de **{len(framework.components)} componentes principales** que trabajaremos juntos.

**Componentes:**
"""

    for i, component in enumerate(framework.components, 1):
        message += f"\n{i}. **{component.name}**: {component.description[:100]}..."

    return response_builder.build_framework_guide_response(
        framework=framework,
        message=message,
        next_steps=[f"Empezar con: {framework.components[0].name}" if framework.components else "Explorar el framework"]
    )


def _handle_analysis(
    state: Dict[str, Any],
    user_message: str,
    topic: TopicCategory,
    context: str
) -> AgentResponse:
    """Maneja la intención de analizar contenido."""
    print("📋 Ejecutando flujo de análisis...")

    # Intentar identificar si hay un framework en uso
    current_framework_id = memory.get_context_variable(state["short_memory"], "current_framework")
    framework = None

    if current_framework_id:
        framework = catalog_tool.get_framework_by_id(state["catalog"], current_framework_id)

    # Analizar el contenido
    analysis = analyzer_agent.analyze_content(
        state["genai_client"],
        user_message,
        framework,
        context
    )

    return response_builder.build_analysis_response(
        analysis=analysis,
        framework=framework,
        message=f"He analizado tu {'descripción del ' + framework.name if framework else 'contenido'}. Aquí está mi retroalimentación:"
    )


def _handle_recommendation(
    state: Dict[str, Any],
    user_message: str,
    topic: TopicCategory,
    context: str
) -> AgentResponse:
    """Maneja la intención de recibir recomendaciones."""
    print("💡 Ejecutando flujo de recomendaciones...")

    # Obtener frameworks relevantes para el tema
    frameworks = framework_agent.get_frameworks_by_topic(state["catalog"], topic)

    if not frameworks:
        # Fallback a todos los frameworks
        frameworks = catalog_tool.get_all_frameworks(state["catalog"])[:3]

    # Limitar a top 3
    frameworks = frameworks[:3]

    message = f"""Basándome en el contexto de nuestra conversación sobre **{topic.value}**, aquí están mis recomendaciones:

**Frameworks recomendados:**
"""

    for i, fw in enumerate(frameworks, 1):
        message += f"\n{i}. **{fw.name}**: {fw.description[:120]}..."

    recommendations = [
        "Selecciona el framework que mejor se alinee con tus objetivos",
        "Dedica tiempo a entender cada componente antes de aplicarlo",
        "Itera y ajusta según los resultados que obtengas"
    ]

    return response_builder.build_recommendation_response(
        message=message,
        frameworks=frameworks,
        recommendations=recommendations
    )


def _handle_general(
    state: Dict[str, Any],
    user_message: str
) -> AgentResponse:
    """Maneja mensajes generales (saludos, ayuda, etc.)."""
    print("👋 Ejecutando flujo general...")

    # Detectar si es un saludo
    if any(word in user_message.lower() for word in ["hola", "buenos", "buenas", "hey", "hi"]):
        message = f"""¡Hola! Soy tu consultor digital de negocios especializado en frameworks estratégicos.

Puedo ayudarte con:
• **Diagnosticar** tu situación y recomendar frameworks apropiados
• **Usar** herramientas como Business Model Canvas, SWOT, SIPOC, etc.
• **Analizar** tus modelos de negocio y darte retroalimentación
• **Recomendar** próximos pasos y mejores prácticas

{catalog_tool.get_catalog_summary(state['catalog'])}

¿En qué puedo ayudarte hoy?"""

    elif "ayuda" in user_message.lower() or "qué puedes" in user_message.lower():
        message = f"""Estoy aquí para ayudarte con consultoría estratégica empresarial.

Tengo acceso a {len(state['catalog'].frameworks)} frameworks de negocio en las áreas de:
- **Estrategia**: Business Model Canvas, SWOT, Value Proposition Canvas, OKR
- **Procesos**: SIPOC, PDCA/PHVA
- **Innovación**: Customer Journey Map

Puedo:
1. Recomendarte qué framework usar según tu situación
2. Guiarte paso a paso en la aplicación de un framework
3. Analizar y dar feedback sobre tu trabajo
4. Sugerir mejores prácticas y próximos pasos

¿Qué te gustaría hacer?"""

    else:
        message = """No estoy seguro de cómo ayudarte con eso.

¿Podrías ser más específico sobre:
- ¿Qué aspecto de tu negocio quieres trabajar?
- ¿Hay algún framework específico que te interese?
- ¿Buscas analizar algo que ya tienes?

Estoy aquí para ayudarte con estrategia, procesos e innovación empresarial."""

    return response_builder.build_response(
        intent=IntentType.GENERAL,
        message=message,
        next_question="¿En qué área te gustaría que te ayude?"
    )


# ===== FUNCIONES DE UTILIDAD =====

def reset_conversation(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Reinicia la conversación manteniendo el usuario y sesión.

    Args:
        state: Estado actual

    Returns:
        Nuevo estado con memoria limpia
    """
    new_state = state.copy()
    new_state["short_memory"] = memory.clear_short_memory()
    print("🔄 Conversación reiniciada")
    return new_state


def get_conversation_history(state: Dict[str, Any]) -> str:
    """
    Obtiene el historial de la conversación actual.

    Args:
        state: Estado actual

    Returns:
        Historial formateado
    """
    return memory.get_context_as_text(state["short_memory"], n=50)
