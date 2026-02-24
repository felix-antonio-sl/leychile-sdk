"""Tests para los modelos Pydantic."""

from datetime import date

from leychile.models import Anexo, Articulo, EstructuraFuncional, Norma, SearchResult


class TestModels:
    def test_articulo(self) -> None:
        art = Articulo(nombre="1", texto="Artículo 1...", id_parte=100)
        assert art.nombre == "1"
        assert art.derogado is False

    def test_estructura_funcional_recursiva(self) -> None:
        hijo = EstructuraFuncional(tipo_parte="Artículo", id_parte=2, texto="art")
        padre = EstructuraFuncional(tipo_parte="Título", id_parte=1, hijos=[hijo])
        assert len(padre.hijos) == 1
        assert padre.hijos[0].tipo_parte == "Artículo"

    def test_norma_articulos_property(self) -> None:
        art = EstructuraFuncional(
            tipo_parte="Artículo", nombre="1", texto="texto art", id_parte=10
        )
        titulo = EstructuraFuncional(
            tipo_parte="Título", id_parte=1, hijos=[art]
        )
        norma = Norma(
            norma_id=1, tipo="Ley", numero="1", titulo="Test",
            estructuras=[titulo],
        )
        assert len(norma.articulos) == 1
        assert norma.articulos[0].nombre == "1"

    def test_norma_get_articulo(self) -> None:
        art = EstructuraFuncional(
            tipo_parte="Artículo", nombre="5", texto="contenido", id_parte=50
        )
        norma = Norma(
            norma_id=1, tipo="Ley", numero="1", titulo="Test",
            estructuras=[art],
        )
        found = norma.get_articulo("5")
        assert found is not None
        assert found.texto == "contenido"

    def test_norma_url(self) -> None:
        norma = Norma(norma_id=141599, tipo="Ley", numero="19628", titulo="Test")
        assert norma.url == "https://www.leychile.cl/Navegar?idNorma=141599"

    def test_search_result(self) -> None:
        sr = SearchResult(uri="http://example.com", titulo="Ley X", id="123")
        assert sr.id == "123"

    def test_anexo(self) -> None:
        a = Anexo(texto="contenido anexo", titulo="Anexo I")
        assert a.titulo == "Anexo I"
