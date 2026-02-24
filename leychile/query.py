"""Orquestador de consultas en lenguaje natural."""

from __future__ import annotations

import httpx

from leychile.models import Norma, QueryResult
from leychile.nlp import extract_search_params
from leychile.parser import parse_norma_xml
from leychile.search import BcnSearcher

XML_BASE_URL = "https://www.leychile.cl/Consulta/obtxml"
USER_AGENT = (
    "Mozilla/5.0 (compatible; LeychileSDK/0.1; "
    "+https://github.com/leychile-sdk)"
)


def execute_query(
    pregunta: str,
    http_client: httpx.Client,
    api_key: str | None = None,
    model: str = "gpt-4o-mini",
    max_results: int = 3,
    max_hits: int = 15,
) -> QueryResult:
    """Ejecuta una consulta en lenguaje natural contra BCN.

    1. Extrae keywords y regex SPARQL de la pregunta (vía LLM o heurísticas)
    2. Busca normas en BCN vía SPARQL multi-estrategia
    3. Recupera las top N normas completas en XML

    Args:
        pregunta: Pregunta en lenguaje natural.
        http_client: Cliente HTTP compartido.
        api_key: API key de OpenAI (o lee OPENAI_API_KEY del entorno).
        model: Modelo de OpenAI a usar.
        max_results: Cuántas normas recuperar completas.
        max_hits: Máximo de resultados SPARQL por query.

    Returns:
        QueryResult con hits, normas completas, y metadata de la búsqueda.
    """
    # Paso 1: Extraer parámetros de búsqueda
    params = extract_search_params(pregunta, api_key=api_key, model=model)
    keywords = params.get("keywords", [])
    searches = params.get("searches", [])

    # Paso 2: Buscar en BCN
    searcher = BcnSearcher(http_client)
    hits = searcher.search(searches, limit_per_query=max_hits)

    # Paso 3: Recuperar normas completas para los top N hits
    normas: list[Norma] = []
    for hit in hits[:max_results]:
        try:
            norma = _fetch_norma(http_client, hit.norma_id)
            normas.append(norma)
        except Exception:
            continue

    return QueryResult(
        pregunta=pregunta,
        keywords=keywords,
        searches=searches,
        hits=hits,
        normas=normas,
    )


def _fetch_norma(http_client: httpx.Client, norma_id: int) -> Norma:
    """Recupera y parsea una norma por ID."""
    response = http_client.get(
        XML_BASE_URL,
        params={"opt": 7, "idNorma": norma_id},
    )
    if response.status_code != 200 or "<Norma" not in response.text:
        raise ValueError(f"No se pudo recuperar norma {norma_id}")
    return parse_norma_xml(response.text)
