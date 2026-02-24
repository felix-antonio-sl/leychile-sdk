"""MCP Server para leychile-sdk.

Expone herramientas de consulta normativa chilena vía Model Context Protocol.

Uso:
    python -m leychile.mcp_server          # stdio (default)
    python -m leychile.mcp_server --sse    # SSE transport
"""

from __future__ import annotations

import os
import sys
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool

from leychile.client import LeychileClient

server = Server("leychile")

# Cliente singleton (reutiliza conexión HTTP y caché)
_client: LeychileClient | None = None


def _get_client() -> LeychileClient:
    global _client
    if _client is None:
        _client = LeychileClient(
            openai_api_key=os.environ.get("OPENAI_API_KEY"),
            openai_model=os.environ.get("LEYCHILE_MODEL", "gpt-4o-mini"),
        )
    return _client


# ─── Tool definitions ────────────────────────────────────────────────


@server.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="get_norma",
            description=(
                "Obtiene metadatos de una norma jurídica chilena (ley, decreto, código, etc.) "
                "por número de ley o ID de norma BCN. Retorna tipo, título, organismos, fechas, "
                "cantidad de artículos y URL."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "id_ley": {
                        "type": "integer",
                        "description": "Número de la ley (ej: 18834 para el Estatuto Administrativo)",
                    },
                    "id_norma": {
                        "type": "integer",
                        "description": "ID único de la norma en BCN (ej: 141599)",
                    },
                },
                "oneOf": [
                    {"required": ["id_ley"]},
                    {"required": ["id_norma"]},
                ],
            },
        ),
        Tool(
            name="get_articulo",
            description=(
                "Obtiene el texto completo de un artículo específico de una norma chilena. "
                "Requiere identificar la norma (por ley o ID) y el número del artículo."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "id_ley": {"type": "integer", "description": "Número de la ley"},
                    "id_norma": {"type": "integer", "description": "ID norma BCN"},
                    "articulo": {
                        "type": "string",
                        "description": "Número/nombre del artículo (ej: '70', '1', '2 BIS')",
                    },
                },
                "required": ["articulo"],
            },
        ),
        Tool(
            name="buscar_articulos",
            description=(
                "Busca artículos dentro de una norma que contengan un texto específico. "
                "Útil para encontrar artículos relevantes sin conocer su número."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "id_ley": {"type": "integer", "description": "Número de la ley"},
                    "id_norma": {"type": "integer", "description": "ID norma BCN"},
                    "texto": {
                        "type": "string",
                        "description": "Texto a buscar en los artículos (case-insensitive)",
                    },
                },
                "required": ["texto"],
            },
        ),
        Tool(
            name="search_normas",
            description=(
                "Busca normas jurídicas chilenas por palabra clave vía SPARQL en datos.bcn.cl. "
                "Retorna títulos y URIs de normas coincidentes."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "keyword": {
                        "type": "string",
                        "description": "Palabra clave de búsqueda (ej: 'teletrabajo', 'comisión de servicio')",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Máximo de resultados (default: 20)",
                        "default": 20,
                    },
                },
                "required": ["keyword"],
            },
        ),
        Tool(
            name="consulta_legal",
            description=(
                "Realiza una consulta en lenguaje natural sobre legislación chilena. "
                "Extrae keywords, busca en BCN vía SPARQL, y recupera normas completas. "
                "Funciona con heurísticas (sin API key) o con OpenAI para mejores resultados. "
                "NO reemplaza asesoría legal profesional."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "pregunta": {
                        "type": "string",
                        "description": "Pregunta en lenguaje natural en español (ej: '¿Qué norma regula el teletrabajo?')",
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Cuántas normas recuperar completas (default: 3)",
                        "default": 3,
                    },
                },
                "required": ["pregunta"],
            },
        ),
    ]


# ─── Tool handlers ───────────────────────────────────────────────────


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    client = _get_client()

    try:
        if name == "get_norma":
            norma = client.get_norma(
                id_ley=arguments.get("id_ley"),
                id_norma=arguments.get("id_norma"),
            )
            text = (
                f"# {norma.tipo} {norma.numero}\n"
                f"**{norma.titulo}**\n\n"
                f"- Organismos: {', '.join(norma.organismos)}\n"
                f"- Promulgación: {norma.fecha_promulgacion}\n"
                f"- Publicación: {norma.fecha_publicacion}\n"
                f"- Versión: {norma.fecha_version}\n"
                f"- Derogado: {'Sí' if norma.derogado else 'No'}\n"
                f"- Materias: {', '.join(norma.materias) if norma.materias else 'N/A'}\n"
                f"- Artículos: {len(norma.articulos)}\n"
                f"- URL: {norma.url}\n"
            )
            return [TextContent(type="text", text=text)]

        elif name == "get_articulo":
            norma = client.get_norma(
                id_ley=arguments.get("id_ley"),
                id_norma=arguments.get("id_norma"),
            )
            art = norma.get_articulo(arguments["articulo"])
            if art is None:
                return [TextContent(
                    type="text",
                    text=f"Artículo {arguments['articulo']} no encontrado en {norma.tipo} {norma.numero}. "
                         f"La norma tiene {len(norma.articulos)} artículos.",
                )]
            estado = " [DEROGADO]" if art.derogado else ""
            text = (
                f"# {norma.tipo} {norma.numero} — Art. {art.nombre}{estado}\n\n"
                f"{art.texto}"
            )
            return [TextContent(type="text", text=text)]

        elif name == "buscar_articulos":
            norma = client.get_norma(
                id_ley=arguments.get("id_ley"),
                id_norma=arguments.get("id_norma"),
            )
            query = arguments["texto"].lower()
            matches = [a for a in norma.articulos if query in a.texto.lower()]

            if not matches:
                return [TextContent(
                    type="text",
                    text=f"No se encontraron artículos con '{arguments['texto']}' en {norma.tipo} {norma.numero}.",
                )]

            parts = [f"# {norma.tipo} {norma.numero} — {len(matches)} artículos con '{arguments['texto']}'\n"]
            for art in matches:
                estado = " [DEROGADO]" if art.derogado else ""
                parts.append(f"## Art. {art.nombre}{estado}\n\n{art.texto}\n")

            return [TextContent(type="text", text="\n".join(parts))]

        elif name == "search_normas":
            results = client.search(
                arguments["keyword"],
                limit=arguments.get("limit", 20),
            )
            if not results:
                return [TextContent(type="text", text=f"Sin resultados para '{arguments['keyword']}'.")]

            lines = [f"# Búsqueda: '{arguments['keyword']}' ({len(results)} resultados)\n"]
            for r in results:
                lines.append(f"- {r.titulo} ({r.uri})")
            return [TextContent(type="text", text="\n".join(lines))]

        elif name == "consulta_legal":
            result = client.query(
                arguments["pregunta"],
                max_results=arguments.get("max_results", 3),
            )

            parts = [
                f"# Consulta: {result.pregunta}\n",
                f"Keywords: {', '.join(result.keywords)}",
                f"Búsquedas SPARQL: {result.searches}\n",
            ]

            if result.hits:
                parts.append(f"## Hits ({len(result.hits)})\n")
                for h in result.hits[:10]:
                    parts.append(f"- [{h.norma_id}] {h.titulo}")

            if result.normas:
                parts.append(f"\n## Normas recuperadas ({len(result.normas)})\n")
                for n in result.normas:
                    parts.append(f"### {n.tipo} {n.numero}: {n.titulo}")
                    parts.append(f"URL: {n.url}")
                    parts.append(f"Artículos: {len(n.articulos)}\n")

                    # Incluir primeros artículos relevantes
                    query_lower = result.pregunta.lower()
                    relevant = [a for a in n.articulos if any(k.lower() in a.texto.lower() for k in result.keywords)]
                    if relevant:
                        parts.append("#### Artículos relevantes\n")
                        for art in relevant[:5]:
                            parts.append(f"**Art. {art.nombre}**\n{art.texto}\n")

            return [TextContent(type="text", text="\n".join(parts))]

        else:
            return [TextContent(type="text", text=f"Herramienta desconocida: {name}")]

    except Exception as e:
        return [TextContent(type="text", text=f"Error: {type(e).__name__}: {e}")]


# ─── Main ─────────────────────────────────────────────────────────────


async def main() -> None:
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
