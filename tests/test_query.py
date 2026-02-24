"""Tests para el orquestador de consultas en lenguaje natural."""

from datetime import date
from unittest.mock import MagicMock, patch

import httpx
import pytest
from pytest_httpx import HTTPXMock

from leychile.models import Norma, QueryResult, SearchHit
from leychile.query import XML_BASE_URL, _fetch_norma, execute_query


SAMPLE_XML_MINIMAL = """<?xml version="1.0" encoding="UTF-8"?>
<Norma xmlns="http://www.leychile.cl/esquemas"
       normaId="999" derogado="no derogado" esTratado="no tratado"
       fechaVersion="2024-01-01">
  <Identificador fechaPromulgacion="2020-01-01" fechaPublicacion="2020-01-15">
    <TiposNumeros>
      <TipoNumero>
        <Tipo>Ley</Tipo>
        <Numero>99999</Numero>
      </TipoNumero>
    </TiposNumeros>
    <Organismos>
      <Organismo>TEST ORG</Organismo>
    </Organismos>
  </Identificador>
  <Metadatos>
    <TituloNorma>TEST NORMA MINIMA</TituloNorma>
  </Metadatos>
  <Encabezado/>
  <EstructurasFuncionales/>
</Norma>
"""


class TestFetchNorma:
    """Tests para _fetch_norma."""

    def test_fetch_and_parse(self, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            url=httpx.URL(XML_BASE_URL, params={"opt": "7", "idNorma": "999"}),
            text=SAMPLE_XML_MINIMAL,
        )

        with httpx.Client() as client:
            norma = _fetch_norma(client, 999)

        assert norma.norma_id == 999
        assert norma.titulo == "TEST NORMA MINIMA"
        assert norma.tipo == "Ley"

    def test_fetch_404_raises(self, httpx_mock: HTTPXMock):
        httpx_mock.add_response(status_code=404, text="Not Found")

        with httpx.Client() as client:
            with pytest.raises(ValueError, match="No se pudo recuperar norma"):
                _fetch_norma(client, 12345)

    def test_fetch_no_norma_tag_raises(self, httpx_mock: HTTPXMock):
        httpx_mock.add_response(text="<html>Error</html>")

        with httpx.Client() as client:
            with pytest.raises(ValueError, match="No se pudo recuperar norma"):
                _fetch_norma(client, 12345)


class TestExecuteQuery:
    """Tests para execute_query (orquestador completo)."""

    @patch("leychile.query.extract_search_params")
    @patch("leychile.query.BcnSearcher")
    @patch("leychile.query._fetch_norma")
    def test_full_pipeline(self, mock_fetch, mock_searcher_cls, mock_extract):
        """Pipeline completo: NLP → SPARQL → fetch normas."""
        # Setup mocks
        mock_extract.return_value = {
            "keywords": ["teletrabajo"],
            "searches": ["TELETRABAJO"],
        }

        mock_searcher = MagicMock()
        mock_searcher.search.return_value = [
            SearchHit(norma_id=1000, titulo="LEY TELETRABAJO"),
            SearchHit(norma_id=2000, titulo="OTRA NORMA"),
        ]
        mock_searcher_cls.return_value = mock_searcher

        norma_mock = MagicMock(spec=Norma)
        mock_fetch.return_value = norma_mock

        # Execute
        with httpx.Client() as client:
            result = execute_query(
                pregunta="teletrabajo",
                http_client=client,
                max_results=1,
                max_hits=10,
            )

        # Verify
        assert isinstance(result, QueryResult)
        assert result.pregunta == "teletrabajo"
        assert result.keywords == ["teletrabajo"]
        assert result.searches == ["TELETRABAJO"]
        assert len(result.hits) == 2
        assert len(result.normas) == 1
        mock_fetch.assert_called_once()

    @patch("leychile.query.extract_search_params")
    @patch("leychile.query.BcnSearcher")
    def test_no_hits_returns_empty_normas(self, mock_searcher_cls, mock_extract):
        mock_extract.return_value = {
            "keywords": ["xyz"],
            "searches": ["XYZ"],
        }
        mock_searcher = MagicMock()
        mock_searcher.search.return_value = []
        mock_searcher_cls.return_value = mock_searcher

        with httpx.Client() as client:
            result = execute_query("xyz", client)

        assert result.hits == []
        assert result.normas == []

    @patch("leychile.query.extract_search_params")
    @patch("leychile.query.BcnSearcher")
    @patch("leychile.query._fetch_norma")
    def test_fetch_failure_skipped(self, mock_fetch, mock_searcher_cls, mock_extract):
        """Si fetch falla para un hit, se salta y continúa."""
        mock_extract.return_value = {
            "keywords": ["test"],
            "searches": ["TEST"],
        }
        mock_searcher = MagicMock()
        mock_searcher.search.return_value = [
            SearchHit(norma_id=1, titulo="NORMA OK"),
            SearchHit(norma_id=2, titulo="NORMA FAIL"),
        ]
        mock_searcher_cls.return_value = mock_searcher

        norma_ok = MagicMock(spec=Norma)
        mock_fetch.side_effect = [norma_ok, ValueError("fallo")]

        with httpx.Client() as client:
            result = execute_query("test", client, max_results=5)

        assert len(result.normas) == 1
        assert mock_fetch.call_count == 2

    @patch("leychile.query.extract_search_params")
    @patch("leychile.query.BcnSearcher")
    def test_max_results_limits_fetches(self, mock_searcher_cls, mock_extract):
        mock_extract.return_value = {"keywords": [], "searches": [".*"]}
        mock_searcher = MagicMock()
        mock_searcher.search.return_value = [
            SearchHit(norma_id=i, titulo=f"NORMA {i}") for i in range(10)
        ]
        mock_searcher_cls.return_value = mock_searcher

        with httpx.Client() as client:
            with patch("leychile.query._fetch_norma") as mock_fetch:
                mock_fetch.return_value = MagicMock(spec=Norma)
                result = execute_query("test", client, max_results=2)

        assert mock_fetch.call_count == 2
