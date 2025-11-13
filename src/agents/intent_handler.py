"""
Sub-agente de detección de intención (programación funcional).
"""
from typing import Any
import json
from google import genai
from google.genai import types
from src.models.schemas import UserIntent, IntentType
from src.config.settings import settings


# ===== CONFIGURACIÓN =====

INTENT_SYSTEM_PROMPT = """Eres un experto en análisis de intenciones para un agente de consultoría de negocios.

Tu tarea es clasificar la intención del usuario en una de estas categorías:

1. **diagnosticar**: El usuario quiere entender su situación, necesita ayuda para identificar qué framework usar, o busca orientación sobre qué herramienta aplicar.
   Ejemplos: "¿Qué herramienta me recomiendas?", "Necesito analizar mi modelo de negocio", "No sé por dónde empezar"

2. **usar**: El usuario quiere aplicar un framework específico, necesita guía paso a paso, o desea trabajar con una herramienta concreta.
   Ejemplos: "Ayúdame a crear un Business Model Canvas", "Quiero usar SWOT", "Guíame con el Lean Canvas"

3. **analizar**: El usuario comparte contenido (texto, descripción de un canvas, etc.) y busca retroalimentación, análisis o evaluación.
   Ejemplos: "Aquí está mi SWOT, ¿qué opinas?", "Analiza esto", "¿Está bien este canvas?"

4. **recomendar**: El usuario solicita sugerencias, mejores prácticas, siguientes pasos o cierre de una sesión.
   Ejemplos: "¿Qué debo hacer ahora?", "Dame recomendaciones", "¿Qué sigue?"

5. **general**: Saludos, preguntas generales, o mensajes que no entran en las categorías anteriores.
   Ejemplos: "Hola", "¿Qué puedes hacer?", "Gracias"

Responde ÚNICAMENTE con un JSON válido en este formato:
{
  "intent": "diagnosticar|usar|analizar|recomendar|general",
  "confidence": 0.95,
  "reasoning": "Explicación breve de por qué elegiste esta intención",
  "extracted_entities": {
    "framework_mentioned": "nombre del framework si se menciona",
    "topic": "tema específico mencionado"
  }
}"""


# ===== FUNCIONES PRINCIPALES =====

def create_genai_client() -> Any:
    """Crea un cliente de Google GenAI."""
    if settings.google_api_key:
        return genai.Client(api_key=settings.google_api_key)
    else:
        return genai.Client()


def detect_intent(
    client: Any,
    user_message: str,
    context: str = ""
) -> UserIntent:
    """
    Detecta la intención del usuario.

    Args:
        client: Cliente de Google GenAI
        user_message: Mensaje del usuario
        context: Contexto conversacional adicional

    Returns:
        Intención detectada con confianza y razonamiento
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
                system_instruction=INTENT_SYSTEM_PROMPT,
                temperature=0.3,
                max_output_tokens=500
            )
        )

        # Parsear respuesta JSON
        result_text = response.text.strip()
        result_text = _clean_json_response(result_text)
        result_data = json.loads(result_text)

        return UserIntent(
            intent=IntentType(result_data["intent"]),
            confidence=result_data["confidence"],
            reasoning=result_data["reasoning"],
            extracted_entities=result_data.get("extracted_entities", {})
        )

    except Exception as e:
        print(f"❌ Error detectando intención: {e}")
        return _fallback_intent(str(e))


# ===== FUNCIONES AUXILIARES =====

def _clean_json_response(text: str) -> str:
    """Limpia la respuesta para extraer JSON válido."""
    text = text.strip()
    if text.startswith("```json"):
        text = text.replace("```json", "").replace("```", "").strip()
    elif text.startswith("```"):
        text = text.replace("```", "").strip()
    return text


def _fallback_intent(error_msg: str) -> UserIntent:
    """Retorna una intención por defecto en caso de error."""
    return UserIntent(
        intent=IntentType.GENERAL,
        confidence=0.5,
        reasoning=f"Error en detección: {error_msg}",
        extracted_entities={}
    )
