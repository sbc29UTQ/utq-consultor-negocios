#!/usr/bin/env python3
"""
UTQ Consultor de Negocios - Agente Principal
Punto de entrada interactivo del sistema.
"""
import sys
from typing import Dict, Any

# Importar el orquestador
from src.agents import orchestrator
from src.tools import response_builder
from src.config.settings import settings


def print_banner():
    """Imprime el banner de bienvenida."""
    banner = """
╔════════════════════════════════════════════════════════════╗
║                                                            ║
║         UTQ CONSULTOR DE NEGOCIOS                         ║
║         Agente Estratégico Inteligente                     ║
║                                                            ║
║         Powered by Google ADK & Gemini                     ║
╚════════════════════════════════════════════════════════════╝

Bienvenido a tu consultor digital de negocios.
Escribe 'salir' para terminar la sesión.
Escribe 'reset' para reiniciar la conversación.
Escribe 'historial' para ver el historial de la conversación.
"""
    print(banner)


def print_response(response):
    """
    Imprime la respuesta del agente formateada.

    Args:
        response: AgentResponse del agente
    """
    print("\n" + "="*60)
    print("🤖 CONSULTOR:")
    print("="*60)
    formatted = response_builder.format_response_as_text(response)
    print(formatted)
    print("="*60 + "\n")


def interactive_mode(user_id: str = "default_user"):
    """
    Modo interactivo de consola.

    Args:
        user_id: ID del usuario
    """
    print_banner()

    # Crear estado inicial del sistema
    print("⏳ Inicializando sistema...")
    state = orchestrator.create_system_state(user_id=user_id)
    print(f"✅ Sistema inicializado. Usuario: {user_id}")
    print(f"📊 {len(state['catalog'].frameworks)} frameworks disponibles\n")

    # Bucle principal
    while True:
        try:
            # Leer input del usuario
            user_input = input("👤 Tú: ").strip()

            if not user_input:
                continue

            # Comandos especiales
            if user_input.lower() == "salir":
                print("\n👋 ¡Hasta luego! Gracias por usar el Consultor de Negocios.\n")
                break

            elif user_input.lower() == "reset":
                state = orchestrator.reset_conversation(state)
                print("✅ Conversación reiniciada.\n")
                continue

            elif user_input.lower() == "historial":
                history = orchestrator.get_conversation_history(state)
                print("\n📜 HISTORIAL DE CONVERSACIÓN:")
                print("-" * 60)
                print(history)
                print("-" * 60 + "\n")
                continue

            # Procesar mensaje
            print("\n⏳ Procesando...")
            response, state = orchestrator.process_message(state, user_input)

            # Mostrar respuesta
            print_response(response)

        except KeyboardInterrupt:
            print("\n\n👋 Sesión interrumpida. ¡Hasta luego!\n")
            break

        except Exception as e:
            print(f"\n❌ Error: {e}")
            if settings.debug_mode:
                import traceback
                traceback.print_exc()
            print("\n💡 Intenta reformular tu pregunta o escribe 'reset' para reiniciar.\n")


def process_single_message(message: str, user_id: str = "default_user") -> Dict[str, Any]:
    """
    Procesa un solo mensaje (útil para APIs).

    Args:
        message: Mensaje del usuario
        user_id: ID del usuario

    Returns:
        Diccionario con la respuesta del agente
    """
    # Crear estado
    state = orchestrator.create_system_state(user_id=user_id)

    # Procesar mensaje
    response, _ = orchestrator.process_message(state, message)

    # Retornar respuesta como diccionario
    return response_builder.format_response_as_json(response)


def main():
    """Función principal."""
    # Verificar argumentos
    if len(sys.argv) > 1:
        if sys.argv[1] == "--help" or sys.argv[1] == "-h":
            print("""
UTQ Consultor de Negocios - Uso:

  python main.py                    Modo interactivo (por defecto)
  python main.py --message "texto"  Procesar un mensaje único
  python main.py --user-id ID       Especificar ID de usuario

Ejemplos:
  python main.py
  python main.py --message "Necesito ayuda con mi modelo de negocio"
  python main.py --user-id user123

Variables de entorno:
  Configura las variables en un archivo .env (ver .env.example)
            """)
            return

        elif sys.argv[1] == "--message":
            if len(sys.argv) < 3:
                print("❌ Error: Debes proporcionar un mensaje después de --message")
                return

            message = sys.argv[2]
            user_id = "default_user"

            # Verificar si hay user_id
            if len(sys.argv) > 3 and sys.argv[3] == "--user-id":
                user_id = sys.argv[4] if len(sys.argv) > 4 else "default_user"

            # Procesar mensaje único
            result = process_single_message(message, user_id)
            print("\n📤 RESPUESTA (JSON):")
            import json
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return

    # Modo interactivo por defecto
    user_id = "default_user"

    # Buscar user_id en argumentos
    if "--user-id" in sys.argv:
        idx = sys.argv.index("--user-id")
        if idx + 1 < len(sys.argv):
            user_id = sys.argv[idx + 1]

    interactive_mode(user_id=user_id)


if __name__ == "__main__":
    main()
