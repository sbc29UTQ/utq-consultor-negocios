"""
Herramienta para gestionar el catálogo de frameworks (programación funcional).
"""
import json
from typing import List, Optional
from pathlib import Path
from src.models.schemas import Framework, FrameworkCatalog, TopicCategory


# ===== CARGA DEL CATÁLOGO =====

def load_catalog(catalog_path: Optional[str] = None) -> FrameworkCatalog:
    """
    Carga el catálogo de frameworks desde el archivo JSON.

    Args:
        catalog_path: Ruta al archivo JSON del catálogo

    Returns:
        Catálogo de frameworks
    """
    if catalog_path is None:
        current_dir = Path(__file__).parent.parent
        catalog_path = current_dir / "data" / "frameworks.json"

    try:
        with open(catalog_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            catalog = FrameworkCatalog(**data)
        print(f"✅ Catálogo cargado: {len(catalog.frameworks)} frameworks disponibles.")
        return catalog
    except FileNotFoundError:
        print(f"❌ Archivo de catálogo no encontrado: {catalog_path}")
        return FrameworkCatalog(frameworks=[])
    except Exception as e:
        print(f"❌ Error cargando catálogo: {e}")
        return FrameworkCatalog(frameworks=[])


# ===== CONSULTAS AL CATÁLOGO =====

def get_all_frameworks(catalog: FrameworkCatalog) -> List[Framework]:
    """Obtiene todos los frameworks del catálogo."""
    return catalog.frameworks


def get_framework_by_id(
    catalog: FrameworkCatalog,
    framework_id: str
) -> Optional[Framework]:
    """
    Obtiene un framework por su ID.

    Args:
        catalog: Catálogo de frameworks
        framework_id: ID del framework

    Returns:
        Framework o None si no se encuentra
    """
    for framework in catalog.frameworks:
        if framework.id == framework_id:
            return framework
    return None


def get_framework_by_name(
    catalog: FrameworkCatalog,
    name: str
) -> Optional[Framework]:
    """
    Obtiene un framework por su nombre (búsqueda parcial, case-insensitive).

    Args:
        catalog: Catálogo de frameworks
        name: Nombre del framework

    Returns:
        Framework o None si no se encuentra
    """
    name_lower = name.lower()
    for framework in catalog.frameworks:
        if name_lower in framework.name.lower():
            return framework
    return None


def get_frameworks_by_category(
    catalog: FrameworkCatalog,
    category: TopicCategory
) -> List[Framework]:
    """
    Obtiene frameworks por categoría.

    Args:
        catalog: Catálogo de frameworks
        category: Categoría del framework

    Returns:
        Lista de frameworks de esa categoría
    """
    return [fw for fw in catalog.frameworks if fw.category == category]


def search_frameworks(
    catalog: FrameworkCatalog,
    query: str
) -> List[Framework]:
    """
    Busca frameworks por término de búsqueda.

    Busca en: nombre, descripción, use_cases

    Args:
        catalog: Catálogo de frameworks
        query: Término de búsqueda

    Returns:
        Lista de frameworks relevantes
    """
    query_lower = query.lower()
    results = []

    for framework in catalog.frameworks:
        # Buscar en nombre
        if query_lower in framework.name.lower():
            results.append(framework)
            continue

        # Buscar en descripción
        if query_lower in framework.description.lower():
            results.append(framework)
            continue

        # Buscar en casos de uso
        for use_case in framework.use_cases:
            if query_lower in use_case.lower():
                results.append(framework)
                break

    return results


# ===== FORMATEO Y PRESENTACIÓN =====

def get_framework_summary(
    catalog: FrameworkCatalog,
    framework_id: str
) -> str:
    """
    Obtiene un resumen textual de un framework.

    Args:
        catalog: Catálogo de frameworks
        framework_id: ID del framework

    Returns:
        Resumen del framework
    """
    framework = get_framework_by_id(catalog, framework_id)
    if not framework:
        return f"Framework '{framework_id}' no encontrado."

    summary_parts = [
        f"📊 **{framework.name}**",
        f"Categoría: {framework.category.value}",
        f"\n{framework.description}",
    ]

    if framework.use_cases:
        summary_parts.append("\n**Casos de uso:**")
        for use_case in framework.use_cases:
            summary_parts.append(f"  • {use_case}")

    if framework.components:
        summary_parts.append(f"\n**Componentes principales:** {len(framework.components)}")
        for i, component in enumerate(framework.components[:3], 1):
            summary_parts.append(f"  {i}. {component.name}")

    if framework.steps:
        summary_parts.append(f"\n**Pasos de implementación:** {len(framework.steps)}")

    return "\n".join(summary_parts)


def get_catalog_summary(catalog: FrameworkCatalog) -> str:
    """
    Obtiene un resumen de todos los frameworks disponibles.

    Args:
        catalog: Catálogo de frameworks

    Returns:
        Resumen textual del catálogo
    """
    if not catalog.frameworks:
        return "No hay frameworks disponibles en el catálogo."

    summary = ["📚 **Frameworks Disponibles:**\n"]

    # Agrupar por categoría
    by_category = {}
    for fw in catalog.frameworks:
        cat = fw.category.value
        if cat not in by_category:
            by_category[cat] = []
        by_category[cat].append(fw)

    for category, frameworks in by_category.items():
        summary.append(f"\n**{category.upper()}** ({len(frameworks)} frameworks):")
        for fw in frameworks:
            summary.append(f"  • {fw.name} - {fw.description[:80]}...")

    return "\n".join(summary)


def get_framework_details(
    catalog: FrameworkCatalog,
    framework_id: str
) -> str:
    """
    Obtiene detalles completos de un framework.

    Args:
        catalog: Catálogo de frameworks
        framework_id: ID del framework

    Returns:
        Detalles completos formateados
    """
    framework = get_framework_by_id(catalog, framework_id)
    if not framework:
        return f"Framework '{framework_id}' no encontrado."

    details = [
        f"# {framework.name}",
        f"\n**Categoría:** {framework.category.value}",
        f"\n## Descripción",
        framework.description,
    ]

    if framework.use_cases:
        details.append("\n## Casos de Uso")
        for use_case in framework.use_cases:
            details.append(f"- {use_case}")

    if framework.components:
        details.append("\n## Componentes")
        for component in framework.components:
            details.append(f"\n### {component.name}")
            details.append(component.description)
            if component.questions:
                details.append("\n**Preguntas clave:**")
                for question in component.questions:
                    details.append(f"- {question}")

    if framework.steps:
        details.append("\n## Pasos de Implementación")
        for i, step in enumerate(framework.steps, 1):
            details.append(f"{i}. {step}")

    if framework.image_url:
        details.append(f"\n**Referencia visual:** {framework.image_url}")

    return "\n".join(details)


# ===== HELPERS =====

def get_frameworks_summary_for_prompt(catalog: FrameworkCatalog) -> str:
    """
    Construye un resumen conciso de frameworks para usar en prompts de LLM.

    Args:
        catalog: Catálogo de frameworks

    Returns:
        Resumen formateado para prompts
    """
    frameworks = get_all_frameworks(catalog)
    summary_parts = []

    for fw in frameworks:
        use_cases = ", ".join(fw.use_cases[:2]) if fw.use_cases else "N/A"
        summary_parts.append(
            f"- **{fw.id}** ({fw.name}): {fw.description[:100]}... Casos: {use_cases}"
        )

    return "\n".join(summary_parts)
