"""
Sub-agente de clasificación temática (programación funcional).
"""
from typing import Any
import json
from google import genai
from google.genai import types
from src.models.schemas import TopicClassification, TopicCategory
from src.config.settings import settings


# ===== CONFIGURACIÓN =====

TOPIC_SYSTEM_PROMPT = """Eres un experto en clasificación temática para consultoría empresarial.

Tu tarea es clasificar la consulta del usuario en una de estas categorías:

1. **estrategia**: Temas relacionados con modelos de negocio, propuestas de valor, análisis competitivo, planificación estratégica, segmentación de clientes, posicionamiento, OKRs, análisis SWOT/FODA.
   Ejemplos: Business Model Canvas, Lean Canvas, SWOT, Value Proposition Canvas, OKR

2. **procesos**: Temas sobre mapeo de procesos, mejora continua, optimización operacional, gestión de calidad, flujos de trabajo, eficiencia.
   Ejemplos: SIPOC, PDCA/PHVA, diagramas de flujo, optimización de procesos

3. **innovacion**: Temas de experiencia del cliente, diseño de servicios, journey maps, design thinking, transformación digital, innovación de productos.
   Ejemplos: Customer Journey Map, Service Design, Design Thinking, innovación

4. **general**: Consultas generales, saludos, o temas que no encajan claramente en las categorías anteriores.

Responde ÚNICAMENTE con un JSON válido en este formato:
{
  "topic": "estrategia|procesos|innovacion|general",
  "confidence": 0.92,
  "reasoning": "Explicación breve de por qué elegiste este tema",
  "subtopics": ["subtema1", "subtema2"]
}"""


# ===== FUNCIONES PRINCIPALES =====

def create_genai_client() -> Any:
    """Crea un cliente de Google GenAI."""
    if settings.google_api_key:
        return genai.Client(api_key=settings.google_api_key)
    else:
        return genai.Client()


def classify_topic(
    client: Any,
    user_message: str,
    context: str = ""
) -> TopicClassification:
    """
    Clasifica el tema de la consulta del usuario.

    Args:
        client: Cliente de Google GenAI
        user_message: Mensaje del usuario
        context: Contexto conversacional adicional

    Returns:
        Clasificación temática con confianza
    """
    try:
        # Construir prompt
        prompt = f"Mensaje del usuario: {user_message}"
        if context:
            prompt = f"Contexto previo:\n{context}\n\n{prompt}"

        # Llamar al modelo
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=TOPIC_SYSTEM_PROMPT,
                temperature=0.3,
                max_output_tokens=500
            )
        )

        # Parsear respuesta JSON
        result_text = response.text.strip()
        result_text = _clean_json_response(result_text)
        result_data = json.loads(result_text)

        return TopicClassification(
            topic=TopicCategory(result_data["topic"]),
            confidence=result_data["confidence"],
            reasoning=result_data["reasoning"],
            subtopics=result_data.get("subtopics", [])
        )

    except Exception as e:
        print(f"❌ Error clasificando tema: {e}")
        return _fallback_classification(str(e))


# ===== FUNCIONES AUXILIARES =====

def _clean_json_response(text: str) -> str:
    """Limpia la respuesta para extraer JSON válido."""
    text = text.strip()
    if text.startswith("```json"):
        text = text.replace("```json", "").replace("```", "").strip()
    elif text.startswith("```"):
        text = text.replace("```", "").strip()
    return text


def _fallback_classification(error_msg: str) -> TopicClassification:
    """Retorna una clasificación por defecto en caso de error."""
    return TopicClassification(
        topic=TopicCategory.GENERAL,
        confidence=0.5,
        reasoning=f"Error en clasificación: {error_msg}",
        subtopics=[]
    )
