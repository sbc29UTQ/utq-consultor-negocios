"""
Sub-agente de análisis y retroalimentación (programación funcional).
"""
from typing import Any, Optional
import json
from google import genai
from google.genai import types
from src.models.schemas import Analysis, Framework
from src.config.settings import settings


# ===== CONFIGURACIÓN =====

ANALYZER_SYSTEM_PROMPT = """Eres un consultor empresarial experto en análisis estratégico y operacional.

Tu tarea es analizar el contenido que comparte el usuario (texto, descripción de canvas, matriz, etc.) y proporcionar retroalimentación profesional y constructiva.

Tu análisis debe incluir:
1. **Resumen**: Una síntesis breve de lo que has revisado
2. **Fortalezas**: Aspectos positivos y bien desarrollados (2-4 puntos)
3. **Áreas de mejora**: Aspectos que podrían fortalecerse (2-4 puntos)
4. **Oportunidades**: Ideas o perspectivas no exploradas (2-3 puntos)
5. **Recomendaciones**: Acciones concretas sugeridas (3-5 puntos)
6. **Próximos pasos**: Acciones inmediatas a tomar (2-3 acciones)

Sé específico, constructivo y orientado a la acción.

Responde ÚNICAMENTE con un JSON válido en este formato:
{
  "summary": "Resumen breve del análisis",
  "strengths": [
    "Fortaleza 1",
    "Fortaleza 2"
  ],
  "weaknesses": [
    "Área de mejora 1",
    "Área de mejora 2"
  ],
  "opportunities": [
    "Oportunidad 1",
    "Oportunidad 2"
  ],
  "recommendations": [
    "Recomendación 1",
    "Recomendación 2",
    "Recomendación 3"
  ],
  "next_actions": [
    "Acción inmediata 1",
    "Acción inmediata 2"
  ]
}"""


# ===== FUNCIONES PRINCIPALES =====

def create_genai_client() -> Any:
    """Crea un cliente de Google GenAI."""
    if settings.google_api_key:
        return genai.Client(api_key=settings.google_api_key)
    else:
        return genai.Client()


def analyze_content(
    client: Any,
    content: str,
    framework: Optional[Framework] = None,
    context: str = ""
) -> Analysis:
    """
    Analiza contenido proporcionado por el usuario.

    Args:
        client: Cliente de Google GenAI
        content: Contenido a analizar
        framework: Framework relacionado (si aplica)
        context: Contexto adicional

    Returns:
        Análisis estructurado con retroalimentación
    """
    try:
        # Construir prompt
        prompt = f"Contenido a analizar:\n{content}"

        if framework:
            prompt = f"Framework: {framework.name}\n\n{prompt}"
            prompt += f"\n\nComponentes del framework:\n"
            for component in framework.components[:5]:
                prompt += f"- {component.name}: {component.description}\n"

        if context:
            prompt += f"\n\nContexto adicional:\n{context}"

        # Llamar al modelo
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=ANALYZER_SYSTEM_PROMPT,
                temperature=0.6,
                max_output_tokens=2048
            )
        )

        # Parsear respuesta JSON
        result_text = response.text.strip()
        result_text = _clean_json_response(result_text)
        result_data = json.loads(result_text)

        return Analysis(
            summary=result_data["summary"],
            strengths=result_data.get("strengths", []),
            weaknesses=result_data.get("weaknesses", []),
            opportunities=result_data.get("opportunities", []),
            recommendations=result_data.get("recommendations", []),
            next_actions=result_data.get("next_actions", [])
        )

    except Exception as e:
        print(f"❌ Error analizando contenido: {e}")
        return _fallback_analysis()


def quick_feedback(client: Any, content: str) -> str:
    """
    Genera feedback rápido sin estructura JSON.

    Args:
        client: Cliente de Google GenAI
        content: Contenido a evaluar

    Returns:
        Feedback en texto plano
    """
    try:
        prompt = f"""Proporciona feedback breve y constructivo (3-4 párrafos) sobre lo siguiente:

{content}

Sé específico y orientado a la acción."""

        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.6,
                max_output_tokens=800
            )
        )

        return response.text.strip()

    except Exception as e:
        print(f"❌ Error generando feedback: {e}")
        return "No se pudo generar feedback en este momento. Por favor, intenta de nuevo."


# ===== FUNCIONES AUXILIARES =====

def _clean_json_response(text: str) -> str:
    """Limpia la respuesta para extraer JSON válido."""
    text = text.strip()
    if text.startswith("```json"):
        text = text.replace("```json", "").replace("```", "").strip()
    elif text.startswith("```"):
        text = text.replace("```", "").strip()
    return text


def _fallback_analysis() -> Analysis:
    """Retorna un análisis por defecto en caso de error."""
    return Analysis(
        summary="No se pudo completar el análisis detallado debido a un error técnico.",
        strengths=["Contenido compartido para revisión"],
        weaknesses=["Se requiere más información para un análisis completo"],
        opportunities=["Proporcionar más detalles para obtener retroalimentación específica"],
        recommendations=["Intenta reformular o compartir más contexto"],
        next_actions=["Proporcionar más información sobre el contexto"]
    )
