"""
Herramienta para construir respuestas estructuradas (programación funcional).
"""
from typing import Optional, List
from src.models.schemas import (
    AgentResponse, IntentType, TopicCategory,
    Framework, Analysis
)


# ===== CONSTRUCCIÓN DE RESPUESTAS =====

def build_response(
    intent: IntentType,
    message: str,
    topic: Optional[TopicCategory] = None,
    framework: Optional[Framework] = None,
    analysis: Optional[Analysis] = None,
    recommendations: List[str] = None,
    next_question: Optional[str] = None,
    follow_up_actions: List[str] = None
) -> AgentResponse:
    """
    Construye una respuesta estructurada del agente.

    Args:
        intent: Intención detectada
        message: Mensaje principal
        topic: Tema identificado
        framework: Framework seleccionado
        analysis: Análisis realizado
        recommendations: Recomendaciones adicionales
        next_question: Pregunta siguiente
        follow_up_actions: Acciones de seguimiento

    Returns:
        Respuesta estructurada
    """
    return AgentResponse(
        intent=intent,
        topic=topic,
        framework=framework,
        analysis=analysis,
        message=message,
        recommendations=recommendations or [],
        next_question=next_question,
        follow_up_actions=follow_up_actions or []
    )


def build_diagnostic_response(
    message: str,
    topic: TopicCategory,
    next_question: str,
    recommendations: List[str] = None
) -> AgentResponse:
    """
    Construye una respuesta para intención de diagnóstico.

    Args:
        message: Mensaje explicativo
        topic: Tema identificado
        next_question: Pregunta exploratoria
        recommendations: Recomendaciones iniciales

    Returns:
        Respuesta estructurada
    """
    return build_response(
        intent=IntentType.DIAGNOSTICAR,
        message=message,
        topic=topic,
        next_question=next_question,
        recommendations=recommendations
    )


def build_framework_guide_response(
    framework: Framework,
    message: str,
    next_steps: List[str]
) -> AgentResponse:
    """
    Construye una respuesta de guía para usar un framework.

    Args:
        framework: Framework a usar
        message: Mensaje introductorio
        next_steps: Pasos siguientes

    Returns:
        Respuesta estructurada
    """
    return build_response(
        intent=IntentType.USAR,
        message=message,
        topic=framework.category,
        framework=framework,
        follow_up_actions=next_steps,
        next_question="¿En qué componente específico te gustaría profundizar primero?"
    )


def build_analysis_response(
    analysis: Analysis,
    framework: Optional[Framework] = None,
    message: str = "He analizado el contenido que compartiste."
) -> AgentResponse:
    """
    Construye una respuesta con análisis y retroalimentación.

    Args:
        analysis: Análisis realizado
        framework: Framework analizado (opcional)
        message: Mensaje introductorio

    Returns:
        Respuesta estructurada
    """
    return build_response(
        intent=IntentType.ANALIZAR,
        message=message,
        analysis=analysis,
        framework=framework,
        follow_up_actions=analysis.next_actions,
        next_question="¿Te gustaría profundizar en algún aspecto específico del análisis?"
    )


def build_recommendation_response(
    message: str,
    frameworks: List[Framework],
    recommendations: List[str],
    next_question: Optional[str] = None
) -> AgentResponse:
    """
    Construye una respuesta con recomendaciones de frameworks.

    Args:
        message: Mensaje explicativo
        frameworks: Frameworks recomendados
        recommendations: Recomendaciones textuales
        next_question: Pregunta siguiente

    Returns:
        Respuesta estructurada
    """
    main_framework = frameworks[0] if frameworks else None

    # Agregar otros frameworks a las recomendaciones
    if len(frameworks) > 1:
        other_frameworks = [f"También considera: {fw.name}" for fw in frameworks[1:]]
        recommendations = recommendations + other_frameworks

    return build_response(
        intent=IntentType.RECOMENDAR,
        message=message,
        framework=main_framework,
        recommendations=recommendations,
        next_question=next_question or "¿Con cuál framework te gustaría empezar?"
    )


def build_error_response(
    error_message: str,
    intent: IntentType = IntentType.GENERAL
) -> AgentResponse:
    """
    Construye una respuesta de error amigable.

    Args:
        error_message: Descripción del error
        intent: Intención actual

    Returns:
        Respuesta estructurada
    """
    return build_response(
        intent=intent,
        message=f"⚠️ {error_message}",
        next_question="¿Podrías reformular tu pregunta o proporcionar más contexto?"
    )


# ===== FORMATEO DE RESPUESTAS =====

def format_response_as_text(response: AgentResponse) -> str:
    """
    Formatea una respuesta estructurada como texto legible.

    Args:
        response: Respuesta estructurada

    Returns:
        Texto formateado
    """
    parts = []

    # Mensaje principal
    parts.append(response.message)

    # Framework si está presente
    if response.framework:
        parts.append(f"\n📊 **Framework:** {response.framework.name}")
        parts.append(f"_{response.framework.description}_")

    # Análisis si está presente
    if response.analysis:
        parts.append("\n## 📋 Análisis")
        parts.append(response.analysis.summary)

        if response.analysis.strengths:
            parts.append("\n### ✅ Fortalezas")
            for strength in response.analysis.strengths:
                parts.append(f"- {strength}")

        if response.analysis.weaknesses:
            parts.append("\n### ⚠️ Áreas de Mejora")
            for weakness in response.analysis.weaknesses:
                parts.append(f"- {weakness}")

        if response.analysis.opportunities:
            parts.append("\n### 💡 Oportunidades")
            for opportunity in response.analysis.opportunities:
                parts.append(f"- {opportunity}")

        if response.analysis.recommendations:
            parts.append("\n### 🎯 Recomendaciones")
            for rec in response.analysis.recommendations:
                parts.append(f"- {rec}")

    # Recomendaciones adicionales
    if response.recommendations:
        parts.append("\n## 💡 Recomendaciones")
        for rec in response.recommendations:
            parts.append(f"- {rec}")

    # Siguiente pregunta
    if response.next_question:
        parts.append(f"\n❓ **Siguiente paso:** {response.next_question}")

    # Acciones de seguimiento
    if response.follow_up_actions:
        parts.append("\n## 📌 Acciones Sugeridas")
        for i, action in enumerate(response.follow_up_actions, 1):
            parts.append(f"{i}. {action}")

    return "\n".join(parts)


def format_response_as_json(response: AgentResponse) -> dict:
    """
    Formatea una respuesta como diccionario JSON.

    Args:
        response: Respuesta estructurada

    Returns:
        Diccionario JSON
    """
    return response.model_dump(mode='json')
