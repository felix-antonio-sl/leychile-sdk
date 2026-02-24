"""CLI para leychile-sdk. Uso: python -m leychile <comando> [opciones]"""

from __future__ import annotations

import argparse
import json
import sys

from leychile.client import LeychileClient


def cmd_get(args: argparse.Namespace) -> None:
    """Obtener una norma completa o un artículo específico."""
    client = LeychileClient()
    try:
        norma = client.get_norma(id_ley=args.ley, id_norma=args.norma)

        if args.articulo:
            art = norma.get_articulo(args.articulo)
            if art is None:
                print(f"Artículo {args.articulo} no encontrado en {norma.tipo} {norma.numero}", file=sys.stderr)
                sys.exit(1)
            if args.json:
                print(json.dumps(art.model_dump(), default=str, ensure_ascii=False, indent=2))
            else:
                print(f"# {norma.tipo} {norma.numero} — Art. {art.nombre}\n")
                print(art.texto)
        else:
            if args.json:
                data = norma.model_dump(exclude={"estructuras"})
                data["articulos"] = [a.model_dump() for a in norma.articulos]
                print(json.dumps(data, default=str, ensure_ascii=False, indent=2))
            else:
                print(f"# {norma.tipo} {norma.numero}")
                print(f"**{norma.titulo}**\n")
                print(f"- Organismos: {', '.join(norma.organismos)}")
                print(f"- Publicación: {norma.fecha_publicacion}")
                print(f"- Derogado: {'Sí' if norma.derogado else 'No'}")
                print(f"- Artículos: {len(norma.articulos)}")
                print(f"- URL: {norma.url}")
                if args.articulos:
                    print(f"\n## Artículos\n")
                    for art in norma.articulos:
                        estado = " [DEROGADO]" if art.derogado else ""
                        print(f"### Art. {art.nombre}{estado}\n")
                        print(art.texto)
                        print()
    finally:
        client.close()


def cmd_search(args: argparse.Namespace) -> None:
    """Buscar normas por palabra clave."""
    client = LeychileClient()
    try:
        results = client.search(args.keyword, limit=args.limit)
        if args.json:
            print(json.dumps([r.model_dump() for r in results], default=str, ensure_ascii=False, indent=2))
        else:
            if not results:
                print("Sin resultados.")
                return
            for r in results:
                print(f"- {r.titulo} ({r.uri})")
    finally:
        client.close()


def cmd_query(args: argparse.Namespace) -> None:
    """Consulta en lenguaje natural."""
    import os

    api_key = args.api_key or os.environ.get("OPENAI_API_KEY")
    client = LeychileClient(openai_api_key=api_key)
    try:
        result = client.query(args.pregunta, max_results=args.max_results)

        if args.json:
            data = result.model_dump(exclude={"normas"})
            data["normas"] = []
            for n in result.normas:
                nd = {"norma_id": n.norma_id, "tipo": n.tipo, "numero": n.numero, "titulo": n.titulo, "url": n.url, "articulos_count": len(n.articulos)}
                data["normas"].append(nd)
            print(json.dumps(data, default=str, ensure_ascii=False, indent=2))
        else:
            print(f"# Consulta: {result.pregunta}\n")
            print(f"Keywords: {', '.join(result.keywords)}")
            print(f"Búsquedas SPARQL: {result.searches}\n")

            if result.hits:
                print(f"## Hits ({len(result.hits)})\n")
                for h in result.hits[:10]:
                    print(f"- [{h.norma_id}] {h.titulo}")

            if result.normas:
                print(f"\n## Normas recuperadas ({len(result.normas)})\n")
                for n in result.normas:
                    print(f"### {n.tipo} {n.numero}: {n.titulo}")
                    print(f"URL: {n.url}")
                    print(f"Artículos: {len(n.articulos)}\n")

            if args.articulos and result.normas:
                for n in result.normas:
                    print(f"\n{'='*60}")
                    print(f"## {n.tipo} {n.numero} — Artículos\n")
                    for art in n.articulos:
                        if not art.derogado:
                            print(f"### Art. {art.nombre}\n{art.texto}\n")
    finally:
        client.close()


def cmd_articulo(args: argparse.Namespace) -> None:
    """Buscar artículos que contengan un texto específico."""
    client = LeychileClient()
    try:
        norma = client.get_norma(id_ley=args.ley, id_norma=args.norma)
        query = args.texto.lower()
        matches = [art for art in norma.articulos if query in art.texto.lower()]

        if args.json:
            print(json.dumps([a.model_dump() for a in matches], default=str, ensure_ascii=False, indent=2))
        else:
            if not matches:
                print(f"No se encontraron artículos con '{args.texto}' en {norma.tipo} {norma.numero}")
                return
            print(f"# {norma.tipo} {norma.numero} — Artículos con '{args.texto}'\n")
            for art in matches:
                estado = " [DEROGADO]" if art.derogado else ""
                print(f"### Art. {art.nombre}{estado}\n")
                print(art.texto)
                print()
    finally:
        client.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="leychile",
        description="SDK Python para Ley Chile (BCN)",
    )
    parser.add_argument("--json", action="store_true", help="Output en JSON")
    sub = parser.add_subparsers(dest="command", required=True)

    # get
    p_get = sub.add_parser("get", help="Obtener norma o artículo")
    p_get.add_argument("--ley", type=int, help="Número de ley")
    p_get.add_argument("--norma", type=int, help="ID de norma BCN")
    p_get.add_argument("--articulo", "-a", help="Número de artículo específico")
    p_get.add_argument("--articulos", action="store_true", help="Mostrar todos los artículos")
    p_get.set_defaults(func=cmd_get)

    # search
    p_search = sub.add_parser("search", help="Buscar normas por keyword")
    p_search.add_argument("keyword", help="Palabra clave")
    p_search.add_argument("--limit", type=int, default=20, help="Máximo resultados")
    p_search.set_defaults(func=cmd_search)

    # query
    p_query = sub.add_parser("query", help="Consulta en lenguaje natural")
    p_query.add_argument("pregunta", help="Pregunta en español")
    p_query.add_argument("--max-results", type=int, default=3, help="Normas a recuperar completas")
    p_query.add_argument("--api-key", help="OpenAI API key (o env OPENAI_API_KEY)")
    p_query.add_argument("--articulos", action="store_true", help="Incluir texto de artículos")
    p_query.set_defaults(func=cmd_query)

    # articulo (búsqueda de texto en artículos)
    p_art = sub.add_parser("find", help="Buscar texto en artículos de una norma")
    p_art.add_argument("texto", help="Texto a buscar")
    p_art.add_argument("--ley", type=int, help="Número de ley")
    p_art.add_argument("--norma", type=int, help="ID de norma BCN")
    p_art.set_defaults(func=cmd_articulo)

    args = parser.parse_args()

    if args.command == "get" and args.ley is None and args.norma is None:
        p_get.error("Debe proporcionar --ley o --norma")
    if args.command == "find" and args.ley is None and args.norma is None:
        p_art.error("Debe proporcionar --ley o --norma")

    # Propagar --json global
    if hasattr(args, "func"):
        args.func(args)


if __name__ == "__main__":
    main()
