"""Tests para el módulo de búsqueda SPARQL multi-estrategia."""

import json
from datetime import date

import httpx
import pytest
from pytest_httpx import HTTPXMock

from leychile.exceptions import ServiceError
from leychile.search import SPARQL_ENDPOINT, BcnSearcher


def _sparql_response(bindings: list[dict]) -> dict:
    """Helper para construir una respuesta SPARQL JSON."""
    return {"results": {"bindings": bindings}}


def _binding(code: int, title: str, pub_date: str | None = None) -> dict:
    """Helper para construir un binding SPARQL."""
    b: dict = {
        "code": {"type": "literal", "value": str(code)},
        "title": {"type": "literal", "value": title},
    }
    if pub_date:
        b["pubDate"] = {"type": "literal", "value": pub_date}
    return b


class TestBcnSearcher:
    """Tests para BcnSearcher."""

    def test_single_pattern_returns_hits(self, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            json=_sparql_response([
                _binding(141599, "SOBRE PROTECCION DE LA VIDA PRIVADA", "1999-08-28"),
                _binding(243203, "APRUEBA POLITICA NACIONAL DE CIBERSEGURIDAD"),
            ]),
        )

        with httpx.Client() as client:
            searcher = BcnSearcher(client)
            hits = searcher.search(["DATOS.*PERSONALES"])

        assert len(hits) == 2
        assert hits[0].norma_id == 141599
        assert hits[0].titulo == "SOBRE PROTECCION DE LA VIDA PRIVADA"
        assert hits[0].fecha_publicacion == date(1999, 8, 28)
        assert hits[1].norma_id == 243203
        assert hits[1].fecha_publicacion is None

    def test_multiple_patterns_deduplicates(self, httpx_mock: HTTPXMock):
        """Múltiples patrones no duplican resultados con el mismo norma_id."""
        response1 = _sparql_response([
            _binding(141599, "SOBRE PROTECCION DE LA VIDA PRIVADA"),
        ])
        response2 = _sparql_response([
            _binding(141599, "SOBRE PROTECCION DE LA VIDA PRIVADA"),
            _binding(999999, "OTRA NORMA"),
        ])
        httpx_mock.add_response(json=response1)
        httpx_mock.add_response(json=response2)

        with httpx.Client() as client:
            searcher = BcnSearcher(client)
            hits = searcher.search(["PATTERN1", "PATTERN2"])

        ids = [h.norma_id for h in hits]
        assert ids == [141599, 999999]

    def test_empty_results(self, httpx_mock: HTTPXMock):
        httpx_mock.add_response(json=_sparql_response([]))

        with httpx.Client() as client:
            searcher = BcnSearcher(client)
            hits = searcher.search(["NO_MATCH_REGEX"])

        assert hits == []

    def test_sparql_error_raises(self, httpx_mock: HTTPXMock):
        httpx_mock.add_response(status_code=500, text="Internal Server Error")

        with httpx.Client() as client:
            searcher = BcnSearcher(client)
            with pytest.raises(ServiceError):
                searcher.search(["ANYTHING"])

    def test_invalid_date_handled(self, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            json=_sparql_response([
                _binding(123, "NORMA TEST", "not-a-date"),
            ])
        )

        with httpx.Client() as client:
            searcher = BcnSearcher(client)
            hits = searcher.search(["TEST"])

        assert len(hits) == 1
        assert hits[0].fecha_publicacion is None

    def test_duplicate_within_single_query(self, httpx_mock: HTTPXMock):
        """Duplicados dentro de una misma respuesta SPARQL se deduplicaron."""
        httpx_mock.add_response(
            json=_sparql_response([
                _binding(100, "NORMA A"),
                _binding(100, "NORMA A (duplicado)"),
                _binding(200, "NORMA B"),
            ])
        )

        with httpx.Client() as client:
            searcher = BcnSearcher(client)
            hits = searcher.search(["REGEX"])

        assert len(hits) == 2
        assert hits[0].norma_id == 100
        assert hits[1].norma_id == 200
