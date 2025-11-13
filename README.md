# UTQ Consultor de Negocios

Agente conversacional inteligente para consultoría estratégica empresarial, implementado en Python usando el **Google ADK (Agent Developer Kit)** con arquitectura funcional.

## Descripción

Este agente actúa como un consultor digital estratégico capaz de:
- **Diagnosticar** situaciones empresariales y recomendar frameworks apropiados
- **Guiar** paso a paso en el uso de herramientas de negocio
- **Analizar** modelos de negocio, matrices y diagramas proporcionados
- **Recomendar** mejores prácticas y próximos pasos

## Características Principales

### Arquitectura Funcional
- Programación funcional pura (sin clases)
- Composición de funciones
- Estado inmutable
- Fácil de probar y mantener

### Frameworks de Negocio Incluidos

**Estrategia:**
- Business Model Canvas
- Lean Canvas
- SWOT (FODA)
- Value Proposition Canvas
- OKR (Objectives and Key Results)

**Procesos:**
- SIPOC
- PDCA/PHVA (Ciclo de Mejora Continua)

**Innovación:**
- Customer Journey Map

### Módulos Funcionales

1. **Intent Handler**: Detecta la intención del usuario (diagnosticar, usar, analizar, recomendar)
2. **Topic Classifier**: Clasifica el tema (estrategia, procesos, innovación)
3. **Framework Selector**: Recomienda el framework más apropiado
4. **Analyzer**: Analiza contenido y genera retroalimentación profesional
5. **Orchestrator**: Coordina todos los módulos y gestiona el flujo conversacional

### Sistema de Memoria

- **Short Memory**: Contexto de la sesión actual (últimos N mensajes)
- **Long Memory**: Historial persistente en Supabase (opcional)
  - Guarda interacciones, análisis y decisiones
  - Permite continuidad entre sesiones

## Instalación

### Prerrequisitos

- Python 3.9 o superior
- Cuenta de Google Cloud con acceso a Gemini API (o API key de Gemini)
- Cuenta de Supabase (opcional, para memoria de largo plazo)

### Pasos de Instalación

1. **Clonar el repositorio:**
```bash
git clone <repository-url>
cd utq-consultor-negocios
```

2. **Crear entorno virtual:**
```bash
python -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate
```

3. **Instalar dependencias:**
```bash
pip install -r requirements.txt
```

4. **Configurar variables de entorno:**
```bash
cp .env.example .env
```

Edita `.env` con tus credenciales:
```env
# Opción 1: Usar Gemini API Key (más simple)
GOOGLE_API_KEY=your-gemini-api-key

# Opción 2: Usar Google Cloud / Vertex AI
GOOGLE_PROJECT_ID=your-project-id
GOOGLE_LOCATION=us-central1
GOOGLE_APPLICATION_CREDENTIALS=path/to/service-account-key.json

# Modelo a usar
GEMINI_MODEL=gemini-1.5-pro

# Supabase (opcional para memoria de largo plazo)
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-anon-key
LONG_MEMORY_ENABLED=true
```

## Uso

### Modo Interactivo (Consola)

```bash
python main.py
```

Comandos disponibles:
- Escribe tu consulta para interactuar con el agente
- `salir` - Terminar la sesión
- `reset` - Reiniciar la conversación
- `historial` - Ver historial de la conversación

### Procesar Mensaje Único

```bash
python main.py --message "Necesito ayuda con mi modelo de negocio"
```

### Especificar Usuario

```bash
python main.py --user-id user123
```

### Uso Programático

```python
from src.agents import orchestrator
from src.tools import response_builder

# Crear estado del sistema
state = orchestrator.create_system_state(user_id="user123")

# Procesar mensaje
response, new_state = orchestrator.process_message(
    state,
    "Necesito ayuda con mi modelo de negocio"
)

# Formatear respuesta
formatted = response_builder.format_response_as_text(response)
print(formatted)
```

## Estructura del Proyecto

```
utq-consultor-negocios/
├── src/
│   ├── agents/                  # Sub-agentes especializados
│   │   ├── intent_handler.py    # Detección de intención
│   │   ├── topic_classifier.py  # Clasificación temática
│   │   ├── framework_selector.py# Selección de frameworks
│   │   ├── analyzer.py          # Análisis y retroalimentación
│   │   └── orchestrator.py      # Orquestador principal
│   ├── tools/                   # Herramientas funcionales
│   │   ├── memory_tool.py       # Gestión de memoria
│   │   ├── framework_catalog.py # Catálogo de frameworks
│   │   └── response_builder.py  # Constructor de respuestas
│   ├── models/                  # Esquemas de datos (Pydantic)
│   │   └── schemas.py
│   ├── config/                  # Configuración
│   │   └── settings.py
│   └── data/                    # Datos del sistema
│       └── frameworks.json      # Catálogo de frameworks
├── main.py                      # Punto de entrada
├── requirements.txt             # Dependencias
├── .env.example                 # Ejemplo de configuración
└── README.md                    # Este archivo
```

## Flujo de Funcionamiento

1. **Usuario envía mensaje** → El orquestador recibe la consulta
2. **Detección de intención** → Intent Handler clasifica la intención
3. **Clasificación temática** → Topic Classifier identifica el tema
4. **Procesamiento según intención:**
   - **Diagnosticar**: Recomienda framework y hace preguntas exploratorias
   - **Usar**: Guía paso a paso con el framework seleccionado
   - **Analizar**: Evalúa contenido y genera retroalimentación
   - **Recomendar**: Sugiere acciones y próximos pasos
5. **Respuesta estructurada** → Response Builder formatea la respuesta
6. **Actualización de memoria** → Se guarda la interacción

## Configuración de Supabase (Opcional)

Para habilitar memoria de largo plazo, crea las siguientes tablas en Supabase:

### Tabla: `interactions`

```sql
CREATE TABLE interactions (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  user_id TEXT NOT NULL,
  session_id TEXT NOT NULL,
  timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  intent TEXT NOT NULL,
  topic TEXT,
  framework_used TEXT,
  user_message TEXT NOT NULL,
  agent_response TEXT NOT NULL,
  analysis_summary TEXT,
  metadata JSONB DEFAULT '{}'::jsonb
);

CREATE INDEX idx_interactions_user_id ON interactions(user_id);
CREATE INDEX idx_interactions_timestamp ON interactions(timestamp DESC);
```

### Tabla: `user_profiles`

```sql
CREATE TABLE user_profiles (
  user_id TEXT PRIMARY KEY,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  last_interaction TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  total_interactions INTEGER DEFAULT 0,
  frameworks_used TEXT[] DEFAULT ARRAY[]::TEXT[],
  topics_of_interest TEXT[] DEFAULT ARRAY[]::TEXT[],
  preferences JSONB DEFAULT '{}'::jsonb
);
```

## Personalización

### Agregar Nuevos Frameworks

Edita `src/data/frameworks.json` y agrega tu framework siguiendo la estructura:

```json
{
  "id": "mi_framework",
  "name": "Mi Framework",
  "category": "estrategia",
  "description": "Descripción del framework",
  "use_cases": ["Caso 1", "Caso 2"],
  "components": [
    {
      "name": "Componente 1",
      "description": "Descripción",
      "questions": ["¿Pregunta 1?"]
    }
  ],
  "steps": ["Paso 1", "Paso 2"],
  "image_url": "https://..."
}
```

### Modificar Comportamiento

Los flujos de intención se encuentran en `src/agents/orchestrator.py`:
- `_handle_diagnostic()`
- `_handle_use_framework()`
- `_handle_analysis()`
- `_handle_recommendation()`
- `_handle_general()`

## Pruebas

```bash
# Instalar dependencias de prueba
pip install pytest pytest-asyncio

# Ejecutar pruebas
pytest
```

## Arquitectura Funcional

Este proyecto usa **programación funcional** en lugar de POO:

- **Funciones puras**: Sin efectos secundarios
- **Inmutabilidad**: El estado no se modifica, se crea nuevo estado
- **Composición**: Funciones que llaman a otras funciones
- **Transparencia referencial**: Mismo input → mismo output

Ejemplo:
```python
# Estado inmutable
state = create_system_state()

# Procesar mensaje (retorna nuevo estado)
response, new_state = process_message(state, "mensaje")

# El estado original no se modifica
```

## Contribuir

1. Fork el repositorio
2. Crea una rama para tu feature (`git checkout -b feature/nueva-funcionalidad`)
3. Commit tus cambios (`git commit -am 'Agregar nueva funcionalidad'`)
4. Push a la rama (`git push origin feature/nueva-funcionalidad`)
5. Crea un Pull Request

## Licencia

[Especificar licencia]

## Soporte

Para preguntas o problemas:
- Abre un issue en GitHub
- Contacta al equipo de desarrollo

## Roadmap

- [ ] Soporte para imágenes (analizar diagramas visuales)
- [ ] API REST con FastAPI
- [ ] Integración con Slack/Teams
- [ ] Dashboard web interactivo
- [ ] Exportar análisis a PDF
- [ ] Plantillas pre-configuradas por industria
- [ ] Análisis multi-framework
- [ ] Colaboración en tiempo real

---

Desarrollado con Google ADK y Gemini AI
