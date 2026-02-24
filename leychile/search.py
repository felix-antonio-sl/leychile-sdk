"""Búsqueda de normas en BCN vía SPARQL multi-estrategia."""

from __future__ import annotations

from datetime import date

import httpx

from leychile.exceptions import ServiceError
from leychile.models import SearchHit

SPARQL_ENDPOINT = "https://datos.bcn.cl/sparql"

SEARCH_QUERY_TEMPLATE = """
PREFIX bcnnorms: <http://datos.bcn.cl/ontologies/bcn-norms#>
PREFIX dc: <http://purl.org/dc/elements/1.1/>
SELECT DISTINCT ?title ?code ?pubDate WHERE {{
  ?n a bcnnorms:Norm ;
     dc:title ?title ;
     bcnnorms:leychileCode ?code .
  OPTIONAL {{ ?n bcnnorms:publishDate ?pubDate }}
  FILTER regex(?title, "{regex}", "i")
}} LIMIT {limit}
"""


class BcnSearcher:
    """Buscador de normas en BCN usando SPARQL multi-estrategia."""

    def __init__(self, http_client: httpx.Client):
        self._http = http_client

    def search(
        self,
        regex_patterns: list[str],
        limit_per_query: int = 15,
    ) -> list[SearchHit]:
        """Ejecuta múltiples búsquedas SPARQL y retorna resultados deduplicados."""
        all_hits: list[SearchHit] = []
        seen_ids: set[int] = set()

        for regex in regex_patterns:
            hits = self._sparql_search(regex, limit_per_query)
            for hit in hits:
                if hit.norma_id not in seen_ids:
                    seen_ids.add(hit.norma_id)
                    all_hits.append(hit)

        return all_hits

    def _sparql_search(self, regex: str, limit: int) -> list[SearchHit]:
        query = SEARCH_QUERY_TEMPLATE.format(regex=regex, limit=limit)

        response = self._http.get(
            SPARQL_ENDPOINT,
            params={"query": query},
            headers={"Accept": "application/sparql-results+json"},
        )
        if response.status_code != 200:
            raise ServiceError(response.status_code, "Error en SPARQL")

        data = response.json()
        bindings = data.get("results", {}).get("bindings", [])

        hits: list[SearchHit] = []
        seen: set[int] = set()
        for b in bindings:
            code = int(b["code"]["value"])
            if code in seen:
                continue
            seen.add(code)

            pub_date = None
            if "pubDate" in b:
                try:
                    pub_date = date.fromisoformat(b["pubDate"]["value"][:10])
                except (ValueError, KeyError):
                    pass

            hits.append(
                SearchHit(
                    norma_id=code,
                    titulo=b["title"]["value"],
                    fecha_publicacion=pub_date,
                )
            )

        return hits
