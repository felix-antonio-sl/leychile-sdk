"""Cliente SPARQL para datos.bcn.cl."""

from __future__ import annotations

import httpx

from leychile.exceptions import ServiceError
from leychile.models import SearchResult

SPARQL_ENDPOINT = "https://datos.bcn.cl/sparql"

PREFIXES = """
PREFIX bcnnorms: <http://datos.bcn.cl/ontologies/bcn-norms#>
PREFIX dc: <http://purl.org/dc/elements/1.1/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
"""


class SparqlClient:
    """Cliente para el endpoint SPARQL de BCN."""

    def __init__(self, http_client: httpx.Client):
        self._http = http_client

    def search(self, keyword: str, limit: int = 20) -> list[SearchResult]:
        """Busca normas por palabra clave en el título."""
        query = f"""{PREFIXES}
SELECT DISTINCT ?n ?id ?title WHERE {{
  ?n a bcnnorms:Norm ;
     dc:title ?title .
  OPTIONAL {{ ?n dc:identifier ?id }}
  FILTER regex(?title, "{keyword}", "i")
}} LIMIT {limit}"""
        return self._execute_search(query)

    def query(self, sparql_query: str) -> list[dict]:
        """Ejecuta una consulta SPARQL arbitraria y retorna resultados crudos."""
        response = self._http.get(
            SPARQL_ENDPOINT,
            params={"query": sparql_query},
            headers={"Accept": "application/sparql-results+json"},
        )
        if response.status_code != 200:
            raise ServiceError(response.status_code, "Error en endpoint SPARQL")
        data = response.json()
        return data.get("results", {}).get("bindings", [])

    def _execute_search(self, query: str) -> list[SearchResult]:
        bindings = self.query(query)
        results = []
        for b in bindings:
            uri = b.get("n", {}).get("value", "")
            titulo = b.get("title", {}).get("value", "")
            id_val = b.get("id", {}).get("value")
            if uri and titulo:
                results.append(SearchResult(uri=uri, titulo=titulo, id=id_val))
        return results
