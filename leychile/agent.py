"""Agente legal con function calling sobre leychile-sdk.

Orquesta un LLM con acceso a herramientas de consulta normativa chilena.
Soporta OpenAI API y cualquier provider compatible (Anthropic vía proxy, etc).

Uso:
    python -m leychile.agent "¿Qué alternativas existen a la comisión de servicio?"
    python -m leychile.agent --interactive
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

from leychile.client import LeychileClient

# ─── Tool definitions for function calling ────────────────────────────

TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "get_norma",
            "description": "Obtiene metadatos de una norma jurídica chilena por número de ley o ID BCN.",
            "parameters": {
                "type": "object",
                "properties": {
                    "id_ley": {"type": "integer", "description": "Número de la ley"},
                    "id_norma": {"type": "integer", "description": "ID único BCN"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_articulo",
            "description": "Obtiene el texto completo de un artículo específico de una norma.",
            "parameters": {
                "type": "object",
                "properties": {
                    "id_ley": {"type": "integer", "description": "Número de la ley"},
                    "id_norma": {"type": "integer", "description": "ID norma BCN"},
                    "articulo": {"type": "string", "description": "Número del artículo (ej: '70')"},
                },
                "required": ["articulo"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "buscar_articulos",
            "description": "Busca artículos dentro de una norma que contengan un texto específico.",
            "parameters": {
                "type": "object",
                "properties": {
                    "id_ley": {"type": "integer", "description": "Número de la ley"},
                    "id_norma": {"type": "integer", "description": "ID norma BCN"},
                    "texto": {"type": "string", "description": "Texto a buscar"},
                },
                "required": ["texto"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_normas",
            "description": "Busca normas por palabra clave vía SPARQL en BCN.",
            "parameters": {
                "type": "object",
                "properties": {
                    "keyword": {"type": "string", "description": "Palabra clave"},
                    "limit": {"type": "integer", "description": "Máximo resultados", "default": 15},
                },
                "required": ["keyword"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "consulta_legal",
            "description": "Consulta en lenguaje natural sobre legislación chilena. Busca y recupera normas relevantes.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pregunta": {"type": "string", "description": "Pregunta en español"},
                    "max_results": {"type": "integer", "description": "Normas a recuperar", "default": 3},
                },
                "required": ["pregunta"],
            },
        },
    },
]


# ─── Tool executor ────────────────────────────────────────────────────


class LegalToolExecutor:
    """Ejecuta herramientas legales usando leychile-sdk."""

    def __init__(self, client: LeychileClient | None = None):
        self.client = client or LeychileClient()

    def execute(self, name: str, arguments: dict[str, Any]) -> str:
        """Ejecuta una tool y retorna resultado como texto."""
        try:
            if name == "get_norma":
                norma = self.client.get_norma(
                    id_ley=arguments.get("id_ley"),
                    id_norma=arguments.get("id_norma"),
                )
                return (
                    f"# {norma.tipo} {norma.numero}\n"
                    f"**{norma.titulo}**\n\n"
                    f"- Organismos: {', '.join(norma.organismos)}\n"
                    f"- Publicación: {norma.fecha_publicacion}\n"
                    f"- Derogado: {'Sí' if norma.derogado else 'No'}\n"
                    f"- Materias: {', '.join(norma.materias) if norma.materias else 'N/A'}\n"
                    f"- Artículos: {len(norma.articulos)}\n"
                    f"- URL: {norma.url}\n"
                )

            elif name == "get_articulo":
                norma = self.client.get_norma(
                    id_ley=arguments.get("id_ley"),
                    id_norma=arguments.get("id_norma"),
                )
                art = norma.get_articulo(arguments["articulo"])
                if art is None:
                    return f"Artículo {arguments['articulo']} no encontrado en {norma.tipo} {norma.numero}."
                estado = " [DEROGADO]" if art.derogado else ""
                return f"# {norma.tipo} {norma.numero} — Art. {art.nombre}{estado}\n\n{art.texto}"

            elif name == "buscar_articulos":
                norma = self.client.get_norma(
                    id_ley=arguments.get("id_ley"),
                    id_norma=arguments.get("id_norma"),
                )
                query = arguments["texto"].lower()
                matches = [a for a in norma.articulos if query in a.texto.lower()]
                if not matches:
                    return f"No se encontraron artículos con '{arguments['texto']}' en {norma.tipo} {norma.numero}."
                parts = [f"# {norma.tipo} {norma.numero} — {len(matches)} artículos con '{arguments['texto']}'\n"]
                for art in matches:
                    estado = " [DEROGADO]" if art.derogado else ""
                    parts.append(f"## Art. {art.nombre}{estado}\n\n{art.texto}\n")
                return "\n".join(parts)

            elif name == "search_normas":
                results = self.client.search(arguments["keyword"], limit=arguments.get("limit", 15))
                if not results:
                    return f"Sin resultados para '{arguments['keyword']}'."
                lines = [f"# Búsqueda: '{arguments['keyword']}' ({len(results)} resultados)\n"]
                for r in results:
                    lines.append(f"- {r.titulo} ({r.uri})")
                return "\n".join(lines)

            elif name == "consulta_legal":
                result = self.client.query(arguments["pregunta"], max_results=arguments.get("max_results", 3))
                parts = [
                    f"# Consulta: {result.pregunta}\n",
                    f"Keywords: {', '.join(result.keywords)}",
                    f"Búsquedas: {result.searches}\n",
                ]
                if result.hits:
                    parts.append(f"## Hits ({len(result.hits)})\n")
                    for h in result.hits[:10]:
                        parts.append(f"- [{h.norma_id}] {h.titulo}")
                if result.normas:
                    parts.append(f"\n## Normas recuperadas ({len(result.normas)})\n")
                    for n in result.normas:
                        parts.append(f"### {n.tipo} {n.numero}: {n.titulo}")
                        parts.append(f"URL: {n.url} | Artículos: {len(n.articulos)}\n")
                return "\n".join(parts)

            else:
                return f"Herramienta desconocida: {name}"

        except Exception as e:
            return f"Error ejecutando {name}: {type(e).__name__}: {e}"

    def close(self) -> None:
        self.client.close()


# ─── Agent loop ───────────────────────────────────────────────────────


def _load_system_prompt() -> str:
    """Carga el prompt de sistema desde agent/SOUL.md."""
    soul_path = Path(__file__).parent.parent / "agent" / "SOUL.md"
    tools_path = Path(__file__).parent.parent / "agent" / "TOOLS.md"

    parts = []
    if soul_path.exists():
        parts.append(soul_path.read_text(encoding="utf-8"))
    if tools_path.exists():
        parts.append(tools_path.read_text(encoding="utf-8"))

    if not parts:
        parts.append(
            "Eres un consultor jurídico especializado en derecho administrativo chileno. "
            "Siempre fundamenta en norma vigente con citas precisas. "
            "Usa las herramientas disponibles para buscar y verificar normativa."
        )

    return "\n\n---\n\n".join(parts)


def run_agent(
    pregunta: str,
    api_key: str | None = None,
    model: str = "gpt-4o-mini",
    base_url: str | None = None,
    max_turns: int = 10,
    verbose: bool = False,
) -> str:
    """Ejecuta el agente legal con una pregunta.

    Args:
        pregunta: Consulta legal en lenguaje natural.
        api_key: API key de OpenAI (o env OPENAI_API_KEY).
        model: Modelo a usar.
        base_url: URL base del API (para providers compatibles).
        max_turns: Máximo de turnos de tool calling.
        verbose: Imprimir tool calls intermedios.

    Returns:
        Respuesta final del agente.
    """
    try:
        from openai import OpenAI
    except ImportError as e:
        raise ImportError("Se requiere openai: pip install 'leychile[nlp]'") from e

    api_key = api_key or os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("Se requiere OPENAI_API_KEY (env o --api-key)")

    client_kwargs: dict[str, Any] = {"api_key": api_key}
    if base_url:
        client_kwargs["base_url"] = base_url

    openai_client = OpenAI(**client_kwargs)
    executor = LegalToolExecutor()

    system_prompt = _load_system_prompt()
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": pregunta},
    ]

    try:
        for turn in range(max_turns):
            response = openai_client.chat.completions.create(
                model=model,
                messages=messages,
                tools=TOOLS_SCHEMA,
                tool_choice="auto",
            )

            msg = response.choices[0].message

            if msg.tool_calls:
                # Agregar mensaje del asistente con tool_calls
                messages.append(msg.model_dump())

                for tc in msg.tool_calls:
                    args = json.loads(tc.function.arguments)
                    if verbose:
                        print(f"  🔧 {tc.function.name}({args})", file=sys.stderr)

                    result = executor.execute(tc.function.name, args)
                    if verbose:
                        preview = result[:200] + "..." if len(result) > 200 else result
                        print(f"  📄 {preview}", file=sys.stderr)

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": result,
                    })
            else:
                # Respuesta final sin tool calls
                return msg.content or ""

        return "[Agente alcanzó límite de turnos sin respuesta final]"

    finally:
        executor.close()


def run_interactive(
    api_key: str | None = None,
    model: str = "gpt-4o-mini",
    base_url: str | None = None,
    verbose: bool = False,
) -> None:
    """Modo interactivo: loop de preguntas."""
    print("🏛️  Consultor Jurídico Administrativo")
    print("    Escribe tu consulta legal. 'salir' para terminar.\n")

    while True:
        try:
            pregunta = input("📋 > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nHasta luego.")
            break

        if not pregunta or pregunta.lower() in ("salir", "exit", "quit"):
            print("Hasta luego.")
            break

        try:
            respuesta = run_agent(
                pregunta,
                api_key=api_key,
                model=model,
                base_url=base_url,
                verbose=verbose,
            )
            print(f"\n{respuesta}\n")
        except Exception as e:
            print(f"\n❌ Error: {e}\n", file=sys.stderr)


# ─── CLI entry point ──────────────────────────────────────────────────


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(
        prog="leychile-agent",
        description="Agente consultor jurídico con acceso a normativa chilena",
    )
    parser.add_argument("pregunta", nargs="?", help="Consulta legal")
    parser.add_argument("--interactive", "-i", action="store_true", help="Modo interactivo")
    parser.add_argument("--api-key", help="OpenAI API key")
    parser.add_argument("--model", default="gpt-4o-mini", help="Modelo (default: gpt-4o-mini)")
    parser.add_argument("--base-url", help="URL base API (para providers compatibles)")
    parser.add_argument("--verbose", "-v", action="store_true", help="Mostrar tool calls")

    args = parser.parse_args()

    if args.interactive:
        run_interactive(
            api_key=args.api_key,
            model=args.model,
            base_url=args.base_url,
            verbose=args.verbose,
        )
    elif args.pregunta:
        respuesta = run_agent(
            args.pregunta,
            api_key=args.api_key,
            model=args.model,
            base_url=args.base_url,
            verbose=args.verbose,
        )
        print(respuesta)
    else:
        parser.error("Proporcione una pregunta o use --interactive")


if __name__ == "__main__":
    main()
