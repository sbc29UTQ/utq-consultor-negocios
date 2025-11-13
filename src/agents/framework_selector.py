"""
Sub-agente de selección de frameworks (programación funcional).
"""
from typing import Any, List
import json
from google import genai
from google.genai import types
from src.models.schemas import FrameworkRecommendation, Framework, FrameworkCatalog, TopicCategory
from src.config.settings import settings
import src.tools.framework_catalog as catalog_tool


# ===== CONFIGURACIÓN =====

def build_framework_selector_prompt(catalog: FrameworkCatalog) -> str:
    """Construye el prompt del sistema para el selector de frameworks."""
    frameworks_summary = catalog_tool.get_frameworks_summary_for_prompt(catalog)

    return f"""Eres un consultor experto en seleccionar frameworks y herramientas de negocio.

FRAMEWORKS DISPONIBLES:
{frameworks_summary}

Tu tarea es recomendar el framework más apropiado basándote en:
1. La situación del usuario
2. Su intención (diagnosticar, usar, analizar)
3. El tema de negocio (estrategia, procesos, innovación)
4. El contexto proporcionado

Responde ÚNICAMENTE con un JSON válido en este formato:
{{
  "framework_id": "id_del_framework",
  "relevance_score": 0.95,
  "reasoning": "Explicación detallada de por qué este framework es el más apropiado",
  "next_steps": [
    "Paso 1 sugerido",
    "Paso 2 sugerido"
  ]
}}

Si no hay un framework claro, recomienda el más versátil para la categoría."""


# ===== FUNCIONES PRINCIPALES =====

def create_genai_client() -> Any:
    """Crea un cliente de Google GenAI."""
    if settings.google_api_key:
        return genai.Client(api_key=settings.google_api_key)
    else:
        return genai.Client()


def select_framework(
    client: Any,
    catalog: FrameworkCatalog,
    user_message: str,
    topic: TopicCategory,
    context: str = ""
) -> FrameworkRecommendation:
    """
    Selecciona el framework más apropiado.

    Args:
        client: Cliente de Google GenAI
        catalog: Catálogo de frameworks
        user_message: Mensaje del usuario
        topic: Tema identificado
        context: Contexto conversacional

    Returns:
        Recomendación de framework
    """
    try:
        # Construir prompt del sistema
        system_prompt = build_framework_selector_prompt(catalog)

        # Construir prompt del usuario
        prompt = f"""Situación del usuario: {user_message}
Tema: {topic.value}"""

        if context:
            prompt += f"\n\nContexto previo:\n{context}"

        # Llamar al modelo
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.4,
                max_output_tokens=800
            )
        )

        # Parsear respuesta JSON
        result_text = response.text.strip()
        result_text = _clean_json_response(result_text)
        result_data = json.loads(result_text)

        # Obtener framework del catálogo
        framework = catalog_tool.get_framework_by_id(catalog, result_data["framework_id"])

        if not framework:
            # Fallback: obtener primer framework de la categoría
            frameworks_in_category = catalog_tool.get_frameworks_by_category(catalog, topic)
            framework = frameworks_in_category[0] if frameworks_in_category else None

        if not framework:
            raise Exception("No se pudo encontrar un framework apropiado")

        return FrameworkRecommendation(
            framework=framework,
            relevance_score=result_data["relevance_score"],
            reasoning=result_data["reasoning"],
            next_steps=result_data.get("next_steps", [])
        )

    except Exception as e:
        print(f"❌ Error seleccionando framework: {e}")
        return _fallback_recommendation(catalog, topic)


def get_frameworks_by_topic(
    catalog: FrameworkCatalog,
    topic: TopicCategory
) -> List[Framework]:
    """
    Obtiene todos los frameworks de una categoría.

    Args:
        catalog: Catálogo de frameworks
        topic: Categoría temática

    Returns:
        Lista de frameworks
    """
    return catalog_tool.get_frameworks_by_category(catalog, topic)


# ===== FUNCIONES AUXILIARES =====

def _clean_json_response(text: str) -> str:
    """Limpia la respuesta para extraer JSON válido."""
    text = text.strip()
    if text.startswith("```json"):
        text = text.replace("```json", "").replace("```", "").strip()
    elif text.startswith("```"):
        text = text.replace("```", "").strip()
    return text


def _fallback_recommendation(
    catalog: FrameworkCatalog,
    topic: TopicCategory
) -> FrameworkRecommendation:
    """
    Recomendación de fallback basada en categoría.

    Args:
        catalog: Catálogo de frameworks
        topic: Categoría temática

    Returns:
        Recomendación básica
    """
    # Mapeo de categoría a framework por defecto
    default_frameworks = {
        TopicCategory.ESTRATEGIA: "business_model_canvas",
        TopicCategory.PROCESOS: "sipoc",
        TopicCategory.INNOVACION: "customer_journey_map"
    }

    framework_id = default_frameworks.get(topic, "business_model_canvas")
    framework = catalog_tool.get_framework_by_id(catalog, framework_id)

    if not framework:
        # Último recurso: primer framework disponible
        all_frameworks = catalog_tool.get_all_frameworks(catalog)
        framework = all_frameworks[0] if all_frameworks else None

    if not framework:
        raise Exception("No hay frameworks disponibles en el catálogo")

    return FrameworkRecommendation(
        framework=framework,
        relevance_score=0.7,
        reasoning=f"Framework recomendado por defecto para {topic.value}",
        next_steps=["Explora los componentes del framework", "Identifica tu caso de uso específico"]
    )
