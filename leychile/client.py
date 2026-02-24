"""Cliente principal del SDK leychile."""

from __future__ import annotations

from pathlib import Path

import httpx

from leychile.cache import NormaCache
from leychile.exceptions import NormaNotFound, ServiceError
from leychile.models import Norma, QueryResult, SearchResult
from leychile.parser import parse_norma_xml
from leychile.query import execute_query
from leychile.sparql import SparqlClient

BASE_URL = "https://www.leychile.cl/Consulta/obtxml"
USER_AGENT = (
    "Mozilla/5.0 (compatible; LeychileSDK/0.1; "
    "+https://github.com/leychile-sdk)"
)


class LeychileClient:
    """Cliente para acceder al web service de Ley Chile (BCN).

    Ejemplo de uso::

        client = LeychileClient()
        norma = client.get_norma(id_ley=19628)
        print(norma.titulo)
    """

    def __init__(
        self,
        cache_ttl: int = 86400,
        cache_dir: Path | None = None,
        timeout: float = 30.0,
        openai_api_key: str | None = None,
        openai_model: str = "gpt-4o-mini",
    ):
        self._http = httpx.Client(
            headers={"User-Agent": USER_AGENT},
            timeout=timeout,
            follow_redirects=True,
        )
        self._cache = NormaCache(cache_dir=cache_dir, ttl=cache_ttl)
        self._sparql = SparqlClient(self._http)
        self._openai_api_key = openai_api_key
        self._openai_model = openai_model

    def get_norma(
        self,
        id_norma: int | None = None,
        id_ley: int | None = None,
        notas_pie: bool = False,
    ) -> Norma:
        """Obtiene una norma por su ID o número de ley.

        Args:
            id_norma: ID único de la norma en BCN.
            id_ley: Número de la ley.
            notas_pie: Incluir notas al pie de BCN.

        Returns:
            Objeto Norma con todos los datos parseados.

        Raises:
            ValueError: Si no se proporciona id_norma ni id_ley.
            NormaNotFound: Si la norma no existe.
            ServiceError: Si el web service falla.
        """
        if id_norma is None and id_ley is None:
            raise ValueError("Debe proporcionar id_norma o id_ley")

        xml_content = self._fetch_xml(id_norma, id_ley, notas_pie)
        return parse_norma_xml(xml_content)

    def get_norma_xml(
        self,
        id_norma: int | None = None,
        id_ley: int | None = None,
        notas_pie: bool = False,
    ) -> str:
        """Obtiene el XML crudo de una norma."""
        if id_norma is None and id_ley is None:
            raise ValueError("Debe proporcionar id_norma o id_ley")
        return self._fetch_xml(id_norma, id_ley, notas_pie)

    def search(self, keyword: str, limit: int = 20) -> list[SearchResult]:
        """Busca normas por palabra clave vía SPARQL."""
        return self._sparql.search(keyword, limit)

    def sparql_query(self, query: str) -> list[dict]:
        """Ejecuta una consulta SPARQL arbitraria."""
        return self._sparql.query(query)

    def query(
        self,
        pregunta: str,
        max_results: int = 3,
        max_hits: int = 15,
    ) -> QueryResult:
        """Consulta en lenguaje natural. Busca normas relevantes en BCN.

        Args:
            pregunta: Pregunta en lenguaje natural en español.
            max_results: Cuántas normas recuperar completas (con artículos).
            max_hits: Máximo de resultados de búsqueda SPARQL.

        Returns:
            QueryResult con hits (búsqueda) y normas (recuperadas completas).
        """
        return execute_query(
            pregunta=pregunta,
            http_client=self._http,
            api_key=self._openai_api_key,
            model=self._openai_model,
            max_results=max_results,
            max_hits=max_hits,
        )

    def clear_cache(self) -> None:
        """Limpia la caché de normas."""
        self._cache.clear()

    def _fetch_xml(
        self,
        id_norma: int | None,
        id_ley: int | None,
        notas_pie: bool,
    ) -> str:
        cache_key = NormaCache.make_key(id_norma, id_ley, notas_pie)

        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached

        params: dict[str, str | int] = {"opt": 7}
        if id_norma is not None:
            params["idNorma"] = id_norma
        else:
            params["idLey"] = id_ley  # type: ignore[assignment]
        if notas_pie:
            params["notaPIE"] = 1

        response = self._http.get(BASE_URL, params=params)

        if response.status_code == 404:
            raise NormaNotFound(id_norma=id_norma, id_ley=id_ley)
        if response.status_code != 200:
            raise ServiceError(response.status_code, response.text[:200])

        xml_content = response.text
        if not xml_content.strip() or "<Norma" not in xml_content:
            raise NormaNotFound(id_norma=id_norma, id_ley=id_ley)

        self._cache.set(cache_key, xml_content)
        return xml_content

    def close(self) -> None:
        """Cierra la conexión HTTP."""
        self._http.close()

    def __enter__(self) -> LeychileClient:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()
